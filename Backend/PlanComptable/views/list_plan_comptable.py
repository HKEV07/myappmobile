from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect

from PlanComptable.services.list_plan_comptable_service import list_plan_comptable_service

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def list_plan_comptable(request):
    """
    API endpoint pour récupérer tous les comptes du plan comptable
    (SQL brut via django.db.connection).
    """
    try:
        entreprise_id = request.query_params.get("entreprise_id")

        if not entreprise_id:
            return Response(
                {"success": False, "message": "Paramètre 'entreprise_id' manquant"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Récupération via service
        comptes = list_plan_comptable_service(entreprise_id)

        return Response({
            "success": True,
            "data": comptes,
            "total": len(comptes)
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "success": False,
            "message": f"Erreur lors de la récupération : {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
