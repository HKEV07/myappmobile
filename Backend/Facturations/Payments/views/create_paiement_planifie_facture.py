import random
from datetime import datetime
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import FacturationFacture, PaiementsPlanifiesFacture
from ..serializers import PaiementPlanifieFactureSerializer


class CreatePaiementPlanifieFacture(APIView):

    def post(self, request):
        # --- Validate body ---
        serializer = PaiementPlanifieFactureSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"success": False, "error": serializer.errors}, status=400)
        
        data = serializer.validated_data

        # --- Validate Entreprise-ID header ---
        entreprise_id = request.query_params.get('entreprise_id')

        if not entreprise_id:
            return Response({
                "success": False,
                "error": "Entreprise-ID manquant dans les headers"
            }, status=400)

        facture_numero = data["facture_numero"]

        # --- Verify facture existence + belongs to enterprise ---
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

        # --- Generate numéro paiement ---
        numero_paiement = f"P-FAC-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

        try:
            with transaction.atomic():
                paiement = PaiementsPlanifiesFacture.objects.create(
                    facture_numero=facture_numero,
                    mode_paiement=data["mode"],
                    montant=data["montant"],
                    numero_paiement=numero_paiement,
                    justificatif=data.get("justificatif") or "",
                    notes=data.get("notes") or f"Paiement pour facture {facture_numero}",
                    date_planifiee=data["date"],
                    cheques=data.get("cheques", []),
                    entreprise_id=entreprise_id,
                )

                print(f"✅ Paiement planifié créé: ID={paiement.id}, Numero={numero_paiement}")

                return Response({
                    "success": True,
                    "id": paiement.id,
                    "numeroPaiement": numero_paiement,
                    "message": "Paiement planifié créé avec succès"
                }, status=201)

        except Exception as e:
            print(f"❌ Erreur: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=500)
