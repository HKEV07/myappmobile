from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Count, Avg, Q
from core.models.models_tables import Fournisseurs
from Entreprises.models import Entreprises

class FournisseursStatsAPIView(APIView):

    def get(self, request):
        entreprise_id = request.query_params.get("entreprise_id")
        
        if not entreprise_id:
            return Response({"success": False, "error": "Entreprise non identifiée"}, status=400)

        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({"success": False, "error": "Entreprise invalide"}, status=400)

        try:
            stats = Fournisseurs.objects.filter(entreprise=entreprise).aggregate(
                total=Count('id'),
                actifs=Count('id', filter=Q(statut='actif')),
                moyenneQualite=Avg('note_qualite'),
                delaiMoyen=Avg('delai_livraison')
            )

            # Formatage
            moyenne_qualite = round(stats['moyenneQualite'] or 0, 1)
            delai_moyen = int(stats['delaiMoyen'] or 0)

            return Response({
                "success": True,
                "stats": {
                    "total": stats['total'],
                    "actifs": stats['actifs'],
                    "moyenneQualite": str(moyenne_qualite),
                    "delaiMoyen": delai_moyen
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(f"Erreur lors de la récupération des statistiques: {str(e)}")
            return Response({"success": False, "error": "Erreur lors de la récupération des statistiques"}, status=500)
