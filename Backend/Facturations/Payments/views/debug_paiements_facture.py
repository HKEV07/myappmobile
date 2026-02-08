from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import (
    FacturationFacture,
    PaiementsPlanifiesFacture,
    PaiementsEffectuesFacture,
)


class DebugPaiementsFacture(APIView):

    def get(self, request, facture_numero):
        try:
            entreprise_id = request.query_params.get('entreprise_id')
            
            print(f"🔍 DEBUG - Recherche de tous les paiements pour facture {facture_numero}")

            # ----------------------------------------
            # 1️⃣ Vérifier facture
            # ----------------------------------------
            facture = (
                FacturationFacture.objects
                .filter(numero=facture_numero, entreprise_0_id=entreprise_id)
                .first()
            )

            print(f"📄 Facture trouvée: {facture}")

            facture_data = {
                "id": facture.id,
                "numero": facture.numero
            } if facture else None

            # ----------------------------------------
            # 2️⃣ Paiements planifiés
            # ----------------------------------------
            planifies = (
                PaiementsPlanifiesFacture.objects
                .filter(facture_numero=facture_numero, entreprise_id=entreprise_id)
                .order_by("date_creation")
            )

            planifies_data = [
                {
                    "id": p.id,
                    "facture_numero": p.facture_numero,
                    "mode_paiement": p.mode_paiement,
                    "montant": float(p.montant),
                    "numero_paiement": p.numero_paiement,
                    "statut": p.statut,
                    "cheques": p.cheques or [],
                    "date_creation": p.date_creation.strftime('%Y-%m-%d %H:%M:%S'),
                }
                for p in planifies
            ]

            print(f"📋 Paiements planifiés: {planifies_data}")

            # ----------------------------------------
            # 3️⃣ Paiements effectués
            # ----------------------------------------
            effectues = (
                PaiementsEffectuesFacture.objects
                .filter(facture_numero=facture_numero, entreprise_id=entreprise_id)
                .order_by("date_creation")
            )

            effectues_data = [
                {
                    "id": e.id,
                    "facture_numero": e.facture_numero,
                    "mode_paiement": e.mode_paiement,
                    "montant": float(e.montant),
                    "numero_paiement": e.numero_paiement,
                    "statut": e.statut,
                    "cheques": e.cheques or [],
                    "date_creation": e.date_creation.strftime('%Y-%m-%d %H:%M:%S'),
                    "paiement_planifie_id": e.paiement_planifie_id,
                }
                for e in effectues
            ]

            print(f"✅ Paiements effectués: {effectues_data}")

            # ----------------------------------------
            # 4️⃣ Response
            # ----------------------------------------
            return Response({
                "facture": facture_data,
                "paiements_planifies": planifies_data,
                "paiements_effectues": effectues_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(f"❌ Erreur debug: {e}")
            return Response({"error": str(e)}, status=500)
