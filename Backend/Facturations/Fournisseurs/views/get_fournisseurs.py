from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Q
from core.models.models_tables import Fournisseurs
from Entreprises.models import Entreprises

class GetFournisseursAPIView(APIView):

    def get(self, request):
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

        # --- 3. Récupération filtres ---
        search = request.query_params.get("search", "").strip()
        categorie = request.query_params.get("categorie", "").strip()
        statut = request.query_params.get("statut", "").strip()

        # --- 4. Construction queryset avec filtres ---
        queryset = Fournisseurs.objects.filter(entreprise=entreprise)

        if search:
            queryset = queryset.filter(
                Q(nom__icontains=search) |
                Q(email__icontains=search) |
                Q(societe__icontains=search) |
                Q(ice__icontains=search)
            )

        if categorie and categorie != "Tous":
            queryset = queryset.filter(categorie=categorie)

        if statut:
            queryset = queryset.filter(statut=statut)

        queryset = queryset.order_by("-date_creation")

        # --- 5. Sérialisation simple ---
        fournisseurs_list = [
            {
                "id": f.id,
                "entreprise_id": f.entreprise.id if f.entreprise else None,
                "nom": f.nom,
                "email": f.email,
                "telephone": f.telephone,
                "adresse": f.adresse,
                "complement_adresse": f.complement_adresse,
                "ville": f.ville,
                "code_postal": f.code_postal,
                "pays": f.pays,
                "societe": f.societe,
                "rib": f.rib,
                "ice": f.ice,
                "delai_livraison": f.delai_livraison,
                "note_qualite": float(f.note_qualite) if f.note_qualite else None,
                "categorie": f.categorie,
                "statut": f.statut,
                "dateCreation": f.date_creation.strftime("%Y-%m-%d %H:%M:%S") if f.date_creation else None
            } for f in queryset
        ]

        return Response({"success": True, "fournisseurs": fournisseurs_list}, status=status.HTTP_200_OK)
