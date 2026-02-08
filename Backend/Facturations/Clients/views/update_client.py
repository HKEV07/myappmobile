from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import Clients
from Entreprises.models import Entreprises
from django.utils import timezone


class UpdateClientAPIView(APIView):

    def put(self, request, client_id):

        data = request.data

        # 1️⃣ Récupérer entreprise_id
        entreprise_id = (
            data.get("entreprise_id") or
            request.query_params.get("entreprise_id") or
            request.headers.get("Entreprise-ID")
        )

        if not entreprise_id:
            return Response({"error": "Entreprise non identifiée"}, status=401)

        try:
            entreprise = Entreprises.objects.get(id=int(entreprise_id))
        except Entreprises.DoesNotExist:
            return Response({"error": "Entreprise invalide"}, status=400)

        # 2️⃣ Vérifications minimales
        if not data.get("nom") or not data.get("email"):
            return Response({"error": "Nom et email sont requis"}, status=400)

        # 3️⃣ Vérification RIB / ICE
        rib = data.get("rib")
        ice = data.get("ice")

        if rib:
            if len(rib) != 24 or not rib.isdigit():
                return Response({"error": "Le RIB doit contenir exactement 24 chiffres"}, status=400)

        if ice:
            if len(ice) != 15 or not ice.isdigit():
                return Response({"error": "L'ICE doit contenir exactement 15 chiffres"}, status=400)

        # 4️⃣ Vérifier que le client appartient à l'entreprise
        try:
            client = Clients.objects.get(id=client_id, entreprise=entreprise)
        except Clients.DoesNotExist:
            return Response(
                {"error": "Client non trouvé ou accès non autorisé"},
                status=404
            )

        # 5️⃣ Mise à jour des champs
        fields = [
            "nom", "email", "telephone", "adresse", "complement_adresse",
            "ville", "code_postal", "pays", "societe", "rib", "ice"
        ]

        for f in fields:
            if f in data:
                setattr(client, f, data.get(f))

        client.date_modification = timezone.now()
        client.save()

        # 6️⃣ Réponse formatée comme Flask
        return Response({
            "message": "Client modifié avec succès",
            "client": {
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
                "entreprise_id": client.entreprise_id
            }
        }, status=200)
