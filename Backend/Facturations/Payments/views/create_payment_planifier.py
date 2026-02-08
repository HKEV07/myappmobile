from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
import random
from core.models.models_tables import PaiementsPlanifies, Devis
import json


class CreatePaiementPlanifieAPIView(APIView):
    """
    Crée un paiement planifié pour un devis.
    """

    def post(self, request):
        data = request.data

        # Vérification des champs obligatoires
        required_fields = ["devis_id", "mode", "montant", "date"]
        for field in required_fields:
            if field not in data:
                return Response(
                    {"success": False, "error": f"Champ manquant: {field}"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Vérifier que le devis existe
        try:
            devis = Devis.objects.get(id=int(data["devis_id"]))
        except Devis.DoesNotExist:
            return Response(
                {"success": False, "error": "Devis non trouvé"},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            # Générer un numéro unique
            numero_paiement = f"P-{timezone.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

            paiement = PaiementsPlanifies.objects.create(
                devis=devis,
                mode_paiement=data["mode"],
                montant=data["montant"],
                numero_paiement=numero_paiement,
                justificatif=data.get("justificatif", ""),
                notes=data.get("notes", ""),
                date_planifiee=data["date"],
                cheques=data.get("cheques", None),
                statut="planifie",
                date_creation=timezone.now(),
                date_modification=timezone.now()
            )

            return Response({
                "success": True,
                "id": paiement.id,
                "numeroPaiement": paiement.numero_paiement,
                "message": "Paiement planifié créé avec succès"
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            print(f"Erreur lors de la création du paiement planifié: {e}")
            return Response(
                {"success": False, "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
