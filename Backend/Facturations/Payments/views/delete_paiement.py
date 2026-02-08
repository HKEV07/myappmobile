from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import PaiementsPlanifies, PaiementsEffectues, Devis
from django.shortcuts import get_object_or_404

from datetime import datetime
from django.db import transaction

from Facturations.Payments.services.calculer_encaisse_devis import calculer_encaisse_devis
from Facturations.Payments.services.verify_and_update_devis import verifier_et_mettre_a_jour_statut_devis



class DeletePaiementAPIView(APIView):

    def delete(self, request):
        paiement_id = request.query_params.get("paiement_id")
        type_paiement = request.query_params.get("type_paiement")

        if not paiement_id or not type_paiement:
            return Response(
                {"success": False, "error": "paiement_id and type_paiement are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                # --- 1️⃣ Get devis_id before deletion ---
                if type_paiement == "planifie":
                    paiement = get_object_or_404(PaiementsPlanifies, id=paiement_id)
                elif type_paiement == "effectue":
                    paiement = get_object_or_404(PaiementsEffectues, id=paiement_id)
                else:
                    return Response(
                        {"success": False, "error": "Invalid type_paiement"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                devis_id = paiement.devis_id

                # --- 2️⃣ Delete paiement ---
                paiement.delete()

                # --- 3️⃣ Recalculate encaisse for effectue only ---
                if type_paiement == "effectue":
                    calculer_encaisse_devis(devis_id)
                    verifier_et_mettre_a_jour_statut_devis(devis_id)

                return Response(
                    {
                        "success": True,
                        "message": f"Paiement {type_paiement} supprimé avec succès"
                    },
                    status=status.HTTP_200_OK
                )

        except Exception as e:
            return Response(
                {"success": False, "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
