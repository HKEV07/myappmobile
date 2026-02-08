"""
Endpoint de debug pour vérifier l'utilisateur connecté
"""
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def debug_current_user(request):
    """Affiche les infos de l'utilisateur actuellement connecté"""
    user = request.user
    
    return Response({
        "user": {
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role if hasattr(user, 'role') else None,
            "cabinet_id": user.cabinet_id if hasattr(user, 'cabinet_id') else None,
        },
        "authenticated": user.is_authenticated,
    })
