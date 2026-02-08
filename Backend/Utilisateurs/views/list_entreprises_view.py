"""
Liste toutes les entreprises pour l'autocomplete/dropdown
"""
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from Entreprises.models import Entreprises


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def list_entreprises(request):
    """
    GET /api/list_entreprises
    
    Retourne la liste de toutes les entreprises avec ID et nom
    Utilisé pour l'autocomplete/dropdown dans le frontend
    
    Response:
    {
        "success": true,
        "data": [
            {"id": 204, "nom": "FANOUS MAROC"},
            {"id": 191, "nom": "LAY"},
            ...
        ]
    }
    """
    try:
        entreprises = Entreprises.objects.all().values('id', 'nom').order_by('nom')
        
        return Response({
            "success": True,
            "data": list(entreprises)
        })
    except Exception as e:
        return Response({
            "success": False,
            "message": f"Erreur: {str(e)}"
        }, status=500)
