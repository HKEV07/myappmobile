from django.views.decorators.csrf import csrf_protect
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.middleware.csrf import get_token
from Auth.services.get_user_by_email import get_user_by_email
import hmac
import hashlib
import logging

logger = logging.getLogger(__name__)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """
    ✅ Vue de connexion améliorée pour navigation privée
    """
    data = request.data
    email = data.get("email")
    password = data.get("password")

    logger.info(f"=== LOGIN ATTEMPT === Email: {email}")

    if not email or not password:
        return Response(
            {"success": False, "error": "Tous les champs sont requis.", "field": "form"},
            status=400
        )

    user_data = get_user_by_email(email)
    
    if not user_data:
        logger.warning(f"❌ Utilisateur non trouvé: {email}")
        return Response(
            {"success": False, "error": "Email invalide.", "field": "email"},
            status=401
        )

    logger.info(f"✅ Utilisateur trouvé: {email}")

    # Déterminer la redirection
    redirect_to = "dashboard"
    if user_data.get("cabinet_id") and user_data.get("role") in ['admin', 'collab']:
        redirect_to = "cabinet"

    # ✅ CRITIQUE: Créer/récupérer l'utilisateur Django
    user, created = User.objects.get_or_create(
        username=email, 
        defaults={"email": email}
    )
    
    # ⭐ IMPORTANT: Vider l'ancienne session avant d'en créer une nouvelle
    if request.session.session_key:
        logger.info(f"🗑️ Suppression ancienne session: {request.session.session_key}")
        request.session.flush()
    
    # ✅ Créer la nouvelle session
    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    
    # ⭐ FORCER la sauvegarde de la session (critique pour navigation privée)
    request.session.modified = True
    request.session.save()
    
    logger.info(f"🍪 Session créée: {request.session.session_key}")
    logger.info(f"🔑 Session data: {dict(request.session)}")

    # ✅ Préparer les données utilisateur
    user_response = {
        "id": user_data.get("id"),
        "email": user_data.get("email"),
        "first_name": user_data.get("first_name"),
        "last_name": user_data.get("last_name"),
        "role": user_data.get("role"),
        "fonction": user_data.get("fonction"),
        "phone": user_data.get("phone"),
        "workspace": user_data.get("workspace"),
        "denomination": user_data.get("denomination"),
        "city": user_data.get("city"),
        "must_change_password": user_data.get("must_change_password", False),
        "entreprise_id": user_data.get("entreprise_id"),
        "cabinet_id": user_data.get("cabinet_id"),
        "role_local": user_data.get("role_local")
    }

    # ✅ Créer la réponse
    response = Response({
        "success": True,
        "message": f"Bienvenue {user_data.get('first_name')}!",
        "user": user_response,
        "redirect_to": redirect_to
    }, status=200)
    
    # ⭐ IMPORTANT: Vérifier que le cookie est bien présent
    if hasattr(response, 'cookies'):
        logger.info(f"🍪 Response cookies: {list(response.cookies.keys())}")
    
    # ⭐ FORCER l'envoi du cookie sessionid (pour navigation privée)
    if request.session.session_key:
        response.set_cookie(
            key='sessionid',
            value=request.session.session_key,
            max_age=request.session.get_expiry_age(),
            secure=request.is_secure(),
            httponly=True,
            samesite='None' if request.is_secure() else 'Lax'
        )
        logger.info(f"✅ Cookie sessionid forcé dans la réponse")
    
    return response


@api_view(['GET'])
@permission_classes([AllowAny])
def get_csrf_token(request):
    """
    ✅ GET endpoint pour récupérer le token CSRF
    """
    django_token = get_token(request)
    
    secret = django_token
    message = "csrf_token_generation"
    token_64 = hmac.new(
        secret.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()
    
    logger.debug(f"🔐 CSRF Token generated: {token_64[:20]}... (length: {len(token_64)})")
    
    response = JsonResponse({
        "detail": "CSRF token generated", 
        "csrftoken": token_64
    })
    
    return response


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def profile_view(request):
    """
    ✅ Vue de profil améliorée avec logs détaillés
    """
    logger.info(f"=== PROFILE VIEW === User: {request.user}")
    logger.info(f"🍪 Session key: {request.session.session_key}")
    logger.info(f"🔑 Session data: {dict(request.session)}")
    logger.info(f"✅ Is authenticated: {request.user.is_authenticated}")
    
    user = request.user

    if not user or not user.is_authenticated:
        logger.warning("❌ Utilisateur non authentifié")
        return Response(
            {"success": False, "error": "Utilisateur non authentifié."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    if not hasattr(user, 'email') or not user.email:
        logger.warning("❌ Utilisateur sans email")
        return Response(
            {"success": False, "error": "Email manquant."},
            status=status.HTTP_400_BAD_REQUEST
        )

    user_data = get_user_by_email(user.email)
    logger.debug(f"📊 User data from DB: {user_data}")
    
    if not user_data:
        logger.warning(f"❌ Aucune donnée trouvée pour: {user.email}")
        return Response(
            {"success": False, "error": "Aucun profil trouvé pour cet utilisateur."},
            status=status.HTTP_404_NOT_FOUND
        )

    user_info = {
        "id": user_data.get("id"),
        "email": user_data.get("email"),
        "first_name": user_data.get("first_name"),
        "last_name": user_data.get("last_name"),
        "role": user_data.get("role"),
        "denomination": user_data.get("denomination"),
        "must_change_password": user_data.get("must_change_password"),
        "entreprise_id": user_data.get("entreprise_id"),
        "cabinet_id": user_data.get("cabinet_id"),
        "city": user_data.get("city"),
        "address": user_data.get("address"),
        "workspace": user_data.get("workspace"),
        "created_at": user_data.get("created_at"),
        "phone": user_data.get("phone"),
    }

    logger.info(f"✅ Profile trouvé: {user_info['email']}")
    
    return Response(
        {"success": True, "user": user_info},
        status=status.HTTP_200_OK
    )
