from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from core.models.models_tables import Fournisseurs
from Entreprises.models import Entreprises

class GetFournisseurAPIView(APIView):

    def get(self, request, fournisseur_id):
        # --- 1. Récupération entreprise_id depuis query params ---
        entreprise_id = request.query_params.get("entreprise_id")
        if not entreprise_id:
            return Response(
                {"success": False, "error": "Entreprise non identifiée"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # --- 2. Vérification entreprise ---
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({"success": False, "error": "Entreprise invalide"}, status=400)

        # --- 3. Récupération du fournisseur ---
        try:
            fournisseur = Fournisseurs.objects.get(id=fournisseur_id, entreprise=entreprise)
        except Fournisseurs.DoesNotExist:
            return Response({"success": False, "error": "Fournisseur non trouvé"}, status=404)

        # --- 4. Sérialisation simple ---
        fournisseur_data = {
            "id": fournisseur.id,
            "entreprise_id": fournisseur.entreprise.id if fournisseur.entreprise else None,
            "nom": fournisseur.nom,
            "email": fournisseur.email,
            "telephone": fournisseur.telephone,
            "adresse": fournisseur.adresse,
            "complement_adresse": fournisseur.complement_adresse,
            "ville": fournisseur.ville,
            "code_postal": fournisseur.code_postal,
            "pays": fournisseur.pays,
            "societe": fournisseur.societe,
            "rib": fournisseur.rib,
            "ice": fournisseur.ice,
            "delai_livraison": fournisseur.delai_livraison,
            "note_qualite": float(fournisseur.note_qualite) if fournisseur.note_qualite else None,
            "categorie": fournisseur.categorie,
            "statut": fournisseur.statut,
            "dateCreation": fournisseur.date_creation.strftime("%Y-%m-%d %H:%M:%S") if fournisseur.date_creation else None
        }

        return Response({"success": True, "fournisseur": fournisseur_data}, status=status.HTTP_200_OK)
