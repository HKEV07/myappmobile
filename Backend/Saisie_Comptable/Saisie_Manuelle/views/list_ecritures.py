from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect

from ..services.get_ecritures import get_ecritures_by_entreprise

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def ecritures_list(request):
    entreprise_id = request.GET.get('entreprise_id')
    result, status_code = get_ecritures_by_entreprise(entreprise_id)
    return Response(result, status=status_code)
