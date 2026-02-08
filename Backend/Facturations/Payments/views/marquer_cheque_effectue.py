# views/paiements.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from django.shortcuts import get_object_or_404
import json
from datetime import datetime
import random

from core.models.models_tables import PaiementsPlanifies, PaiementsEffectues, Devis

from Facturations.Payments.services.calculer_encaisse_devis import calculer_encaisse_devis
from Facturations.Payments.services.verify_and_update_devis import verifier_et_mettre_a_jour_statut_devis



class MarquerChequeEffectueAPIView(APIView):

    def post(self, request, paiement_id, cheque_index):

        try:
            paiement = get_object_or_404(
                PaiementsPlanifies,
                id=paiement_id,
                statut="planifie"
            )

            devis_id = paiement.devis_id

            # --- Parse des chèques ---
            cheques_data = paiement.cheques or []
            if isinstance(cheques_data, str):
                cheques_data = json.loads(cheques_data)

            # Vérifier que l'index existe
            if cheque_index < 0 or cheque_index >= len(cheques_data):
                return Response(
                    {"success": False, "error": "Chèque non trouvé"},
                    status=status.HTTP_404_NOT_FOUND
                )

            cheque = cheques_data[cheque_index]

            # --- Création paiement effectué ---
            numero_paiement_effectue = f"E-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

            with transaction.atomic():
                nouveau_paiement = PaiementsEffectues.objects.create(
                    paiement_planifie_id=paiement_id,
                    devis_id=devis_id,
                    mode_paiement=paiement.mode_paiement,
                    montant=float(cheque["montant"]),
                    numero_paiement=numero_paiement_effectue,
                    justificatif="",
                    notes=f"Chèque {cheque_index + 1} du paiement planifié {paiement_id}",
                    date_effectue=datetime.today().date(),
                    cheques=json.dumps([cheque]),
                )

                # --- Mise à jour des chèques restants ---
                cheques_data.pop(cheque_index)

                if len(cheques_data) == 0:
                    # Tous les chèques effectués → paiement planifié effectué
                    paiement.statut = "effectue"
                    paiement.cheques = None
                else:
                    paiement.cheques = json.dumps(cheques_data)

                paiement.date_modification = datetime.now()
                paiement.save()

                # --- Recalcul encaisse ---
                total_encaisse = calculer_encaisse_devis(devis_id)

                # --- Update statut devis ---
                verifier_et_mettre_a_jour_statut_devis(devis_id)

                nouveau_statut = Devis.objects.get(id=devis_id).statut

            # --- Réponse ---
            return Response({
                "success": True,
                "id": nouveau_paiement.id,
                "numeroPaiement": nouveau_paiement.numero_paiement,
                "encaisse": total_encaisse,
                "message": f"Chèque {cheque_index + 1} marqué comme effectué avec succès",
                "nouveau_statut_devis": nouveau_statut,
                "cheques_restants": len(cheques_data),
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {"success": False, "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
