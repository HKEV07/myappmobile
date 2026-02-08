"""
Endpoint pour vérifier le code d'email reçu

Cette vue permet à l'utilisateur de :
1. Recevoir un code par email
2. Saisir le code reçu
3. Confirmer que l'email est valide
"""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
import logging
from Utilisateurs.models.email_verification import EmailVerificationCode

logger = logging.getLogger('utilisateurs.views')


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_email_code(request):
    """
    Vérifier le code d'email reçu par l'utilisateur
    
    POST /api/utilisateurs/verify-email-code
    {
        "email": "user@example.com",
        "verification_code": "123456"
    }
    
    Réponse:
    {
        "success": true,
        "message": "Email vérifié avec succès!",
        "email": "user@example.com"
    }
    """
    
    email = request.data.get("email", "").strip()
    verification_code = request.data.get("verification_code", "").strip()
    
    logger.info(f"=== DÉBUT VÉRIFICATION CODE ===")
    logger.info(f"Email: {email}, Code: {verification_code}")
    
    # Validation basique
    if not email or not verification_code:
        logger.warning(f"Données manquantes - Email: {email}, Code: {verification_code}")
        return Response(
            {
                "success": False,
                "error": "Email et code sont obligatoires"
            },
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if len(verification_code) != 6 or not verification_code.isdigit():
        logger.warning(f"Format de code invalide: {verification_code}")
        return Response(
            {
                "success": False,
                "error": "Le code doit être un nombre de 6 chiffres"
            },
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Vérifier le code
    try:
        is_valid, message = EmailVerificationCode.verify_code(email, verification_code)
        
        if is_valid:
            logger.info(f"✅ Code vérifié avec succès pour {email}")
            return Response(
                {
                    "success": True,
                    "message": "Email vérifié avec succès!",
                    "email": email
                },
                status=status.HTTP_200_OK
            )
        else:
            logger.warning(f"❌ Vérification échouée pour {email}: {message}")
            return Response(
                {
                    "success": False,
                    "error": message
                },
                status=status.HTTP_400_BAD_REQUEST
            )
    
    except Exception as e:
        logger.error(f"❌ Erreur lors de la vérification: {str(e)}", exc_info=True)
        return Response(
            {
                "success": False,
                "error": "Erreur lors de la vérification du code"
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def resend_verification_code(request):
    """
    Renvoyer un code de vérification si le précédent a expiré
    
    POST /api/utilisateurs/resend-verification-code
    {
        "email": "user@example.com"
    }
    
    Réponse:
    {
        "success": true,
        "message": "Code renvoyé à user@example.com",
        "expires_in_minutes": 15
    }
    """
    from Utilisateurs.utils.email_sender import send_validation_email
    
    email = request.data.get("email", "").strip()
    
    logger.info(f"=== DÉBUT RENVOI CODE ===")
    logger.info(f"Email: {email}")
    
    if not email or "@" not in email:
        logger.warning(f"Email invalide: {email}")
        return Response(
            {
                "success": False,
                "error": "Email invalide"
            },
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Créer un nouveau code
        verification = EmailVerificationCode.create_code(email, validity_minutes=15)
        logger.info(f"Code créé pour {email}: {verification.code}")
        
        # Envoyer l'email
        try:
            send_validation_email(email, verification.code)
            logger.info(f"✅ Code renvoyé par email à {email}")
            
            return Response(
                {
                    "success": True,
                    "message": f"Code renvoyé à {email}",
                    "expires_in_minutes": 15
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            logger.error(f"❌ Erreur envoi email: {str(e)}", exc_info=True)
            return Response(
                {
                    "success": False,
                    "error": "Erreur lors de l'envoi du code. Essayez plus tard."
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    except Exception as e:
        logger.error(f"❌ Erreur lors de la création du code: {str(e)}", exc_info=True)
        return Response(
            {
                "success": False,
                "error": "Erreur lors de la création du code"
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def get_verification_status(request):
    """
    Obtenir le statut de vérification d'un email
    
    GET /api/utilisateurs/verification-status?email=user@example.com
    
    Réponse:
    {
        "email": "user@example.com",
        "is_verified": false,
        "expires_in_seconds": 450,
        "attempts_remaining": 5
    }
    """
    
    email = request.query_params.get("email", "").strip()
    
    if not email:
        return Response(
            {"error": "Email requis"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        verification = EmailVerificationCode.objects.get(email=email, is_verified=False)
        
        from django.utils import timezone
        from datetime import timedelta
        
        remaining_seconds = (verification.expires_at - timezone.now()).total_seconds()
        
        return Response(
            {
                "email": email,
                "is_verified": verification.is_verified,
                "is_expired": verification.is_expired,
                "expires_in_seconds": max(0, int(remaining_seconds)),
                "attempts_remaining": max(0, 5 - verification.attempts)
            },
            status=status.HTTP_200_OK
        )
    
    except EmailVerificationCode.DoesNotExist:
        return Response(
            {
                "email": email,
                "is_verified": True,
                "message": "Email déjà vérifié ou code expiré"
            },
            status=status.HTTP_200_OK
        )
    
    except Exception as e:
        logger.error(f"❌ Erreur: {str(e)}", exc_info=True)
        return Response(
            {"error": "Erreur serveur"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
