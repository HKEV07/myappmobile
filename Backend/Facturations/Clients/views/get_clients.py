from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from core.models.models_tables import Clients
 
 
class GetClientsAPIView(APIView):
    """
    Récupère tous les clients d'une entreprise.
    """
 
    def get(self, request):
 
        # 1️⃣ Récupération entreprise_id (query param ou header)
        entreprise_id = (
            request.query_params.get("entreprise_id")
            or request.headers.get("Entreprise-ID")
        )
 
        if not entreprise_id:
            return Response(
                {"error": "Entreprise non identifiée. Veuillez vous reconnecter."},
                status=status.HTTP_401_UNAUTHORIZED
            )
 
        # 2️⃣ Validation entreprise_id
        try:
            entreprise_id = int(entreprise_id)
        except ValueError:
            return Response(
                {"error": "Entreprise ID invalide."},
                status=status.HTTP_400_BAD_REQUEST
            )
 
        try:
            # 3️⃣ Récupération ORM
            clients = (
                Clients.objects
                .filter(entreprise_id=entreprise_id)
                .order_by("-date_creation")
            )
 
            # 4️⃣ Formatage
            clients_list = []
 
            for client in clients:
                clients_list.append({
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
                    "dateCreation": (
                        client.date_creation.strftime("%Y-%m-%d")
                        if client.date_creation else None
                    ),
                    "entreprise_id": client.entreprise_id,
                })
 
            return Response(clients_list, status=status.HTTP_200_OK)
 
        except Exception as e:
            print("❌ Erreur lors de la récupération des clients:", e)
            return Response(
                {"error": "Impossible de récupérer les clients"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
