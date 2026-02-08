from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from Tva_operations.models.TvaDeclarations import TvaDeclarations
from Tva_operations.models.HistoriqueDeclarations import HistoriqueDeclarations
from Tva_operations.models.TvaOperations import TvaOperations

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_all_tva_declarations(request):
    """
    Récupère toutes les lignes de la table tva_declarations.
    Exemple : GET /api/get_all_tva_declarations/
    """
    try:
        Historique=HistoriqueDeclarations.objects.all().order_by('-annee', '-date_action')
        declarations = TvaDeclarations.objects.all().order_by('-annee', '-periode')
        operations = TvaOperations.objects.all()
        return Response(operations.values(), status=200)
    except Exception as e:
        return Response({"error": str(e)}, status=500)
