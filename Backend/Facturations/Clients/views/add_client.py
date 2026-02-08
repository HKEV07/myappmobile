# views/clients.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone

from core.models.models_tables import Clients, Entreprises

class AddClientAPIView(APIView):

    def post(self, request):
        data = request.data

        # --- 1. Récupération entreprise_id ---
        entreprise_id = request.query_params.get("entreprise_id") or data.get("entreprise_id")

        if not entreprise_id:
            return Response({
                "error": "Entreprise non identifiée. Veuillez vous reconnecter."
            }, status=status.HTTP_401_UNAUTHORIZED)

        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({"error": "Entreprise invalide."}, status=400)

        # --- 2. Extraction des données ---
        nom = data.get("nom")
        email = data.get("email")
        telephone = data.get("telephone")
        adresse = data.get("adresse")
        complement_adresse = data.get("complement_adresse")
        ville = data.get("ville")
        code_postal = data.get("code_postal")
        pays = data.get("pays")
        societe = data.get("societe")
        rib = data.get("rib")
        ice = data.get("ice")

        # --- 3. Validation ---
        if not nom or not email:
            return Response({"error": "Nom et email sont requis"}, status=400)

        # Validation RIB → 24 chiffres dans ta version
        if rib:
            if not rib.isdigit() or len(rib) != 24:
                return Response({"error": "Le RIB doit contenir exactement 24 chiffres"}, status=400)

        # Validation ICE → 15 chiffres
        if ice:
            if not ice.isdigit() or len(ice) != 15:
                return Response({"error": "L'ICE doit contenir exactement 15 chiffres"}, status=400)

        # --- 4. Création ORM ---
        try:
            new_client = Clients.objects.create(
                nom=nom,
                email=email,
                telephone=telephone,
                adresse=adresse,
                complement_adresse=complement_adresse,
                ville=ville,
                code_postal=code_postal,
                pays=pays,
                societe=societe,
                rib=rib,
                ice=ice,
                entreprise=entreprise,
                date_creation=timezone.now(),
            )

            # --- 5. Réponse ---
            return Response({
                "message": "Client ajouté avec succès",
                "client": {
                    "id": new_client.id,
                    "nom": new_client.nom,
                    "email": new_client.email,
                    "telephone": new_client.telephone,
                    "adresse": new_client.adresse,
                    "complement_adresse": new_client.complement_adresse,
                    "ville": new_client.ville,
                    "code_postal": new_client.code_postal,
                    "pays": new_client.pays,
                    "societe": new_client.societe,
                    "rib": new_client.rib,
                    "ice": new_client.ice,
                    "dateCreation": new_client.date_creation.strftime('%Y-%m-%d'),
                    "entreprise_id": entreprise_id
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(f"Erreur lors de l'ajout: {e}")
            return Response({"error": "Impossible d'ajouter le client"}, status=500)
