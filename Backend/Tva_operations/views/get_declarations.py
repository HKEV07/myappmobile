# # views/declarations.py

# from rest_framework.decorators import api_view, authentication_classes, permission_classes
# from rest_framework.authentication import SessionAuthentication
# from rest_framework.permissions import IsAuthenticated
# from rest_framework.response import Response
# from django.views.decorators.csrf import csrf_protect

# from ..models.HistoriqueDeclarations import HistoriqueDeclarations
# from ..serializers import HistoriqueDeclarationSerializer


# @csrf_protect
# @api_view(['GET'])
# @authentication_classes([SessionAuthentication])
# @permission_classes([IsAuthenticated])
# def get_declarations(request):
#     """
#     Récupère les déclarations TVA pour une entreprise donnée.
#     Exemple : /api/declarations/?entreprise_id=12
#     """

#     try:
#         entreprise_id = request.GET.get("entreprise_id")

#         if not entreprise_id:
#             return Response(
#                 {"error": "Le paramètre 'entreprise_id' est requis."},
#                 status=400
#             )

#         # Requête ORM Django
#         declarations = HistoriqueDeclarations.objects.filter(
#             societe_id=entreprise_id
#         ).order_by('-annee', '-date_action')

#         # Sérialisation
#         serializer = HistoriqueDeclarationSerializer(declarations, many=True)


#         # Construire exactement la liste comme avant
#         result = []
#         for d in serializer.data:
#             result.append({
#                 "id": d["id"],
#                 "nom": d["nom"],
#                 "date_action": d["date_action"][:10],  # "YYYY-MM-DD"
#                 "periode": d["periode"],
#                 "annee": d["annee"],
#                 "regime": d["regime"],
#                 "action": d["action"]
#             })

#         return Response(result, status=200)

#     except Exception as e:
#         print(f"❌ Erreur dans get_declarations: {e}")
#         return Response(
#             {"error": "Erreur serveur", "details": str(e)},
#             status=500
#         )

from rest_framework.viewsets import ReadOnlyModelViewSet
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from ..models.HistoriqueDeclarations import HistoriqueDeclarations
from ..serializers import HistoriqueDeclarationSerializer

class GetDeclarations(ReadOnlyModelViewSet): 
    """
    API DRF pour récupérer les déclarations TVA d'une entreprise.
    Exemple : /api/declarations/?entreprise_id=12
    """
    queryset = HistoriqueDeclarations.objects.all().order_by('-annee', '-date_action')
    serializer_class = HistoriqueDeclarationSerializer
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        entreprise_id = self.request.query_params.get("entreprise_id")
        if entreprise_id:
            return self.queryset.filter(societe_id=entreprise_id)
        return self.queryset.none()
