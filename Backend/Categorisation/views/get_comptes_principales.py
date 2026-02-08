from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from Categorisation.services.get_comptes_principales import get_comptes_principaux_by_entreprise

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_comptes_principales(request):
    """
    Récupère les comptes principaux d'une entreprise via ORM.
    Paramètre GET attendu : entreprise_id
    """
    entreprise_id = request.query_params.get('entreprise_id')
    if not entreprise_id:
        return Response({"error": "Missing entreprise_id"}, status=400)

    try:
        entreprise_id = int(entreprise_id)
    except ValueError:
        return Response({"error": "Invalid entreprise_id"}, status=400)

    try:
        comptes = list(get_comptes_principaux_by_entreprise(entreprise_id))
        return Response(comptes, status=200)
    except Exception as e:
        return Response({"error": str(e)}, status=500)
