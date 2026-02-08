from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.response import Response
from Auth.services.get_user_by_email import get_user_by_email

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def refresh_view(request):
    user_email = request.user.email
    user = get_user_by_email(user_email)
    if not user:
        return Response({"success": False, "error": "Utilisateur introuvable."}, status=404)

    refresh = RefreshToken.for_user(None)
    refresh["id"] = user["id"]
    refresh["role"] = user.get("role")
    refresh["denomination"] = user.get("denomination")
    refresh["must_change_password"] = user.get("must_change_password", False)
    refresh["entreprise_id"] = user.get("entreprise_id")

    return Response({"success": True, "access_token": str(refresh.access_token)}, status=200)
