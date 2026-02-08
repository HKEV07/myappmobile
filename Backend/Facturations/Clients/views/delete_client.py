from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from core.models.models_tables import Clients
from Entreprises.models import Entreprises


class DeleteClientAPIView(APIView):

    def delete(self, request, client_id):

        # 1️⃣ Récupérer entreprise_id (query param ou header)
        entreprise_id = (
            request.query_params.get("entreprise_id")
            or request.headers.get("Entreprise-ID")
        )

        if not entreprise_id:
            return Response(
                {"error": "Entreprise non identifiée."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # 2️⃣ Vérifier que l'entreprise existe
        try:
            entreprise_id = int(entreprise_id)
        except ValueError:
            return Response(
                {"error": "Entreprise ID invalide."},
                status=status.HTTP_400_BAD_REQUEST
            )

        entreprise = get_object_or_404(Entreprises, id=entreprise_id)

        # 3️⃣ Vérifier que le client existe ET appartient à l'entreprise
        client = get_object_or_404(
            Clients,
            id=client_id,
            entreprise=entreprise
        )

        # 4️⃣ Supprimer
        client.delete()

        return Response(
            {"message": "Client supprimé avec succès"},
            status=status.HTTP_200_OK
        )
