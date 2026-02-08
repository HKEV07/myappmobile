from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from core.models.models_tables import Fournisseurs
from Entreprises.models import Entreprises

class FournisseursCategoriesAPIView(APIView):

    def get(self, request):
        entreprise_id = request.query_params.get("entreprise_id")

        if not entreprise_id:
            return Response({"success": False, "error": "Entreprise non identifiée"}, status=400)

        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({"success": False, "error": "Entreprise invalide"}, status=400)

        try:
            categories = (
                Fournisseurs.objects
                .filter(entreprise=entreprise)
                .values_list('categorie', flat=True)
                .distinct()
                .order_by('categorie')
            )

            # Convertir en liste Python
            categories_list = list(categories)

            return Response({
                "success": True,
                "categories": categories_list
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(f"Erreur lors de la récupération des catégories: {str(e)}")
            return Response({
                "success": False,
                "error": "Erreur lors de la récupération des catégories"
            }, status=500)
