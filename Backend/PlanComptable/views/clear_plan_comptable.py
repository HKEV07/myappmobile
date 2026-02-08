from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect

from PlanComptable.services.clear_plan_comptable_service import clear_plan_comptable_service

@api_view(['DELETE'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def clear_plan_comptable(request):
    """
    API endpoint to clear the 'plan_comptable' table (for tests or maintenance).
    Uses raw SQL (no ORM).
    """
    try:
        count_before = clear_plan_comptable_service()

        return Response({
            "success": True,
            "message": f"{count_before} comptes supprimés de la table plan_comptable"
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "success": False,
            "message": f"Erreur lors de la suppression : {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
