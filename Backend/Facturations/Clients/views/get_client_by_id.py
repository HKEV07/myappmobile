from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from core.models.models_tables import Clients
from Entreprises.models import Entreprises

class GetClientByIdAPIView(APIView):

    def get(self, request, client_id):
        # --- 1. Récupération entreprise_id depuis params ---
        entreprise_id = request.query_params.get("entreprise_id")

        if not entreprise_id:
            return Response(
                {"error": "Entreprise non identifiée."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response(
                {"error": "Entreprise invalide."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # --- 2. Récupération du client ---
        try:
            client = get_object_or_404(Clients, id=client_id, entreprise=entreprise)

            client_data = {
                "id": client.id,
                "nom": client.nom,
                "email": client.email,
                "telephone": client.telephone,
                "adresse": client.adresse,
                "complement_adresse": client.complement_adresse,
                "ville": client.ville,
                "code_postal": client.code_postal,
                "pays": client.pays,
                "societe": client.societe,
                "rib": client.rib,
                "ice": client.ice,
                "dateCreation": client.date_creation.strftime('%Y-%m-%d') if client.date_creation else None,
                "entreprise_id": entreprise_id
            }

            return Response(client_data, status=status.HTTP_200_OK)

        except Exception as e:
            print(f"Erreur récupération client: {e}")
            return Response(
                {"error": "Impossible de récupérer le client"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
