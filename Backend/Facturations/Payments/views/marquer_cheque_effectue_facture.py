import json
import random
from datetime import datetime

from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import (
    PaiementsPlanifiesFacture,
    PaiementsEffectuesFacture,
    FacturationFacture
)
from Facturations.Payments.services.verifier_et_mettre_a_jour_facture import verifier_et_mettre_a_jour_facture
from Facturations.Payments.services.consommer_stock_reserve_facture import consommer_stock_reserve_facture


class MarquerChequeEffectueFacture(APIView):

    @transaction.atomic
    def post(self, request, paiement_id, cheque_index):
        try:
            entreprise_id = request.query_params.get('entreprise_id')

            facture_numero = request.data.get("facture_numero")
            if not facture_numero:
                return Response({
                    "success": False,
                    "error": "Numéro de facture manquant"
                }, status=400)

            # -----------------------------
            # ⭐ Vérifier paiement planifié
            # -----------------------------
            paiement = (
                PaiementsPlanifiesFacture.objects
                .filter(id=paiement_id, entreprise_id=entreprise_id)
                .select_related()
                .first()
            )

            if not paiement:
                return Response({
                    "success": False,
                    "error": "Paiement planifié non trouvé ou n'appartient pas à votre entreprise"
                }, status=404)

            print(f"🔄 Paiement planifié trouvé: {paiement_id}")

            # -----------------------------
            # ⭐ Charger les chèques
            # -----------------------------
            cheques = paiement.cheques or []

            if cheque_index < 0 or cheque_index >= len(cheques):
                return Response({
                    "success": False,
                    "error": "Chèque non trouvé"
                }, status=404)

            cheque = cheques[cheque_index]
            montant_cheque = float(
                cheque.get("montant") or cheque.get("amount") or 0
            )

            print(f"💰 Chèque sélectionné: {cheque}")

            # -----------------------------
            # ⭐ Créer un paiement effectué
            # -----------------------------
            numero_paiement = f"E-FAC-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

            paiement_effectue = PaiementsEffectuesFacture.objects.create(
                paiement_planifie=paiement,
                facture_numero=paiement.facture_numero,
                mode_paiement=paiement.mode_paiement,
                montant=montant_cheque,
                numero_paiement=numero_paiement,
                justificatif=paiement.justificatif or f"Chèque {cheque.get('numero', '')} effectué",
                notes=paiement.notes or f"Paiement chèque pour facture {paiement.facture_numero}",
                date_effectue=datetime.now().date(),
                cheques=[cheque],
                entreprise_id=entreprise_id
            )

            print(f"✅ Paiement effectué créé: {paiement_effectue.id}")

            # -----------------------------
            # ⭐ Mettre à jour le paiement planifié
            # -----------------------------
            cheques_restants = [
                c for i, c in enumerate(cheques) if i != cheque_index
            ]

            paiement_planifie_restant = None
            
            if cheques_restants:
                paiement.cheques = cheques_restants
                paiement.montant = sum(
                    float(c.get("montant") or c.get("amount") or 0)
                    for c in cheques_restants
                )
                paiement.save(update_fields=["cheques", "montant", "date_modification"])
                print(f"📋 Paiement planifié mis à jour ({len(cheques_restants)} chèques restants)")
                
                paiement_planifie_restant = {
                    "id": str(paiement.id),
                    "montant": float(paiement.montant),
                    "cheques": paiement.cheques,
                    "cheques_count": len(cheques_restants),
                    "mode": paiement.mode_paiement,
                    "date": paiement.date_planifiee.isoformat(),
                    "justificatif": paiement.justificatif or "",
                    "notes": paiement.notes or "",
                    "typePaiement": "planifie"
                }
            else:
                paiement.delete()
                print(f"🗑️ Paiement planifié supprimé (plus de chèques)")

            # -----------------------------
            # ⭐ Consommer stock réservé
            # -----------------------------
            consommer_stock_reserve_facture(
                paiement.facture_numero, montant_cheque
            )

            # -----------------------------
            # ⭐ Mettre à jour statut facture
            # -----------------------------
            verifier_et_mettre_a_jour_facture(
                paiement.facture_numero
            )

            # -----------------------------
            # ⭐ Retourner les informations complètes
            # -----------------------------
            return Response({
                "success": True,
                "paiement_effectue": {
                    "id": str(paiement_effectue.id),
                    "mode": paiement_effectue.mode_paiement,
                    "montant": float(paiement_effectue.montant),
                    "numeroPaiement": paiement_effectue.numero_paiement,
                    "justificatif": paiement_effectue.justificatif or "",
                    "notes": paiement_effectue.notes or "",
                    "date": paiement_effectue.date_effectue.isoformat(),
                    "typePaiement": "effectue",
                    "cheques": paiement_effectue.cheques or [],
                    "factureNumero": paiement_effectue.facture_numero
                },
                "paiement_planifie_restant": paiement_planifie_restant,
                "message": "Chèque marqué comme effectué avec succès",
                "cheques_restants": len(cheques_restants)
            }, status=200)

        except Exception as e:
            print(f"❌ Erreur: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=500)
