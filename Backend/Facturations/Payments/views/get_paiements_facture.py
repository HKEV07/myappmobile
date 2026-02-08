import json
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import (
    FacturationFacture,
    PaiementsPlanifiesFacture,
    PaiementsEffectuesFacture,
)
class GetPaiementsFacture(APIView):

    def get(self, request, facture_numero):
        try:
            entreprise_id = request.query_params.get('entreprise_id')
            
            # --- Verify facture belongs to enterprise ---
            facture = (
                FacturationFacture.objects
                .filter(numero=facture_numero, entreprise_0_id=entreprise_id)
                .first()
            )

            if not facture:
                return Response({
                    "success": False,
                    "error": "Facture non trouvée ou n'appartient pas à votre entreprise"
                }, status=404)

            print(f"🔍 Facture trouvée: {facture.numero} (Entreprise {entreprise_id})")

            # -----------------------------
            # ⭐ 1. Paiements PLANIFIÉS
            # -----------------------------
            paiements_planifies = (
                PaiementsPlanifiesFacture.objects
                .filter(
                    facture_numero=facture_numero,
                    entreprise_id=entreprise_id,
                    statut="planifie"
                )
                .order_by("date_planifiee")
            )

            planifies_formatted = []
            for p in paiements_planifies:
                cheques = p.cheques or []

                planifies_formatted.append({
                    "id": str(p.id),
                    "mode": p.mode_paiement,
                    "montant": float(p.montant),
                    "numeroPaiement": p.numero_paiement,
                    "justificatif": p.justificatif or "",
                    "notes": p.notes or "",
                    "date": p.date_planifiee.strftime('%Y-%m-%d') if p.date_planifiee else "",
                    "statut": p.statut or "planifie",
                    "cheques": cheques,
                    "typePaiement": "planifie",
                    "date_creation": p.date_creation.strftime('%Y-%m-%d %H:%M:%S') if p.date_creation else "",
                    "factureNumero": facture_numero,
                })

            # -----------------------------
            # ⭐ 2. Paiements EFFECTUÉS
            # -----------------------------
            paiements_effectues = (
                PaiementsEffectuesFacture.objects
                .filter(
                    facture_numero=facture_numero,
                    entreprise_id=entreprise_id
                )
                .order_by("-date_effectue")
            )

            effectues_formatted = []
            for e in paiements_effectues:
                cheques = e.cheques or []

                effectues_formatted.append({
                    "id": str(e.id),
                    "mode": e.mode_paiement,
                    "montant": float(e.montant),
                    "numeroPaiement": e.numero_paiement,
                    "justificatif": e.justificatif or "",
                    "notes": e.notes or "",
                    "date": e.date_effectue.strftime('%Y-%m-%d') if e.date_effectue else "",
                    "statut": e.statut or "effectue",
                    "cheques": cheques,
                    "typePaiement": "effectue",
                    "date_creation": e.date_creation.strftime('%Y-%m-%d %H:%M:%S') if e.date_creation else "",
                    "paiement_planifie_id": e.paiement_planifie_id,
                    "factureNumero": facture_numero,
                })

            # -----------------------------
            # ⭐ Final Response
            # -----------------------------
            return Response({
                "success": True,
                "paiements_planifies": planifies_formatted,
                "paiements_effectues": effectues_formatted,
                "total_planifie": sum(p["montant"] for p in planifies_formatted),
                "total_effectue": sum(e["montant"] for e in effectues_formatted),
                "message": (
                    f"Paiements chargés: {len(planifies_formatted)} planifiés, "
                    f"{len(effectues_formatted)} effectués"
                )
            }, status=200)

        except Exception as e:
            print(f"❌ Erreur générale: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=500)

