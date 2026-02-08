# myapp/decorators/jwt_user_required.py

from functools import wraps
from django.http import JsonResponse
from rest_framework import status
from rest_framework_simplejwt.authentication import JWTAuthentication
from Utilisateurs.services.utilisateurs_services import get_user_by_email

def jwt_user_required(view_func):
    """
    Decorator pour vérifier un utilisateur via JWT.
    Injecte `current_user` dans la vue si authentifié.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        auth = JWTAuthentication()
        try:
            validated_token = auth.get_validated_token(auth.get_raw_token(request.headers.get("Authorization")))
            email = validated_token.get("email") or validated_token.get("sub")
            current_user = get_user_by_email(email)
            if not current_user:
                return JsonResponse({"error": "Utilisateur non authentifié"}, status=status.HTTP_401_UNAUTHORIZED)
            # Inject current_user into kwargs
            kwargs["current_user"] = current_user
            return view_func(request, *args, **kwargs)
        except Exception:
            return JsonResponse({"error": "Token invalide ou manquant"}, status=status.HTTP_401_UNAUTHORIZED)
    return _wrapped_view
