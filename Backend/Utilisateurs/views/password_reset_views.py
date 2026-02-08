from urllib.parse import quote

from django.conf import settings
from django.core.signing import dumps, loads, BadSignature, SignatureExpired
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth.hashers import make_password, check_password

from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status

from Utilisateurs.models import Users
from Utilisateurs.utils.email_sender import send_password_reset_email


SALT = "password-reset"
TOKEN_MAX_AGE_SECONDS = 60 * 60  # 60 minutes


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([SessionAuthentication])
@csrf_protect
def request_password_reset(request):
    """
    Public endpoint to request a password reset.
    - Input: { "email": string }
    - Always returns 200 to avoid email enumeration.
    - Sends a reset email if user exists.
    """
    email = (request.data.get("email") or "").strip().lower()
    if not email:
        return Response({"success": False, "error": "Email manquant"}, status=status.HTTP_400_BAD_REQUEST)

    user = Users.objects.filter(email=email).first()

    if user:
        payload = {"uid": user.id, "email": email}
        token = dumps(payload, salt=SALT)
        frontend_base = getattr(settings, "FRONTEND_URL", "http://localhost:3000")
        reset_url = f"{frontend_base}/auth/reset-password?token={quote(token)}&email={quote(email)}"
        try:
            send_password_reset_email(email, reset_url)
        except Exception as e:
            # Do not leak to client; log server-side
            print("❌ Failed to send reset email:", e)

    # Generic response
    return Response({"success": True, "message": "Si un compte existe, un email a été envoyé."}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([SessionAuthentication])
@csrf_protect
def confirm_password_reset(request):
    """
    Public endpoint to confirm password reset with signed token.
    - Input: { "token": string, "email": string, "new_password": string }
    - Validates signature and age; updates Users.password
    """
    token = request.data.get("token")
    email = (request.data.get("email") or "").strip().lower()
    new_password = request.data.get("new_password")

    if not token or not email or not new_password:
        return Response({"success": False, "error": "Champs manquants"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        data = loads(token, salt=SALT, max_age=TOKEN_MAX_AGE_SECONDS)
    except SignatureExpired:
        return Response({"success": False, "error": "Lien expiré"}, status=status.HTTP_400_BAD_REQUEST)
    except BadSignature:
        return Response({"success": False, "error": "Lien invalide"}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        print("❌ Token validation error:", e)
        return Response({"success": False, "error": "Erreur de validation du lien"}, status=status.HTTP_400_BAD_REQUEST)

    if (data or {}).get("email") != email:
        return Response({"success": False, "error": "Email non correspondant"}, status=status.HTTP_400_BAD_REQUEST)

    uid = (data or {}).get("uid")
    user = Users.objects.filter(id=uid, email=email).first()
    if not user:
        return Response({"success": False, "error": "Utilisateur introuvable"}, status=status.HTTP_404_NOT_FOUND)

    # ✅ Prevent reusing old password
    if user.password and check_password(new_password, user.password):
        return Response(
            {"success": False, "error": "Vous ne pouvez pas réutiliser votre ancien mot de passe. Veuillez en choisir un nouveau."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        user.password = make_password(new_password)
        # After a successful reset, do not force another change at login
        if hasattr(user, "must_change_password"):
            user.must_change_password = True
        user.save()
        return Response({"success": True, "message": "Mot de passe réinitialisé"}, status=status.HTTP_200_OK)
    except Exception as e:
        print("❌ Error updating password:", e)
        return Response({"success": False, "error": "Erreur serveur"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
