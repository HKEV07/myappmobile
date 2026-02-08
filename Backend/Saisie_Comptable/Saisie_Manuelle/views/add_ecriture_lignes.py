from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect

from ..services.add_ecriture_lignes import add_ecriture_lignes_service

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def add_ecriture_lignes_view(request):
    data = request.data  # DRF parse automatiquement le JSON
    result, status_code = add_ecriture_lignes_service(data)
    return Response(result, status=status_code)
