import random
import string
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from django.views.decorators.csrf import csrf_protect
from rest_framework.response import Response
from rest_framework import status
from Utilisateurs.utils.email_sender import send_validation_email
from django.db import IntegrityError
from Entreprises.models import Entreprises
# Temporary in-memory store (same as your Django dict)
validation_codes = {}

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
def validate_email(request):
    email = request.data.get("email")

    if not email:
        return Response(
            {"success": False, "error": "Email manquant"},
            status=status.HTTP_400_BAD_REQUEST
        )
    print("laparde de verification d'email est:")

    # Vérifier si l'email existe déjà dans une entreprise
    try:
        entreprise = Entreprises.objects.filter(email=email).first()
        if entreprise:
            return Response(
                {
                    "success": False,
                    "error": f"L'email est déjà utilisé par l'entreprise « {entreprise.nom} »."
                },
                status=status.HTTP_409_CONFLICT
            )
    except Exception as e:
        return Response(
            {"success": False, "error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    # Générer le code une fois la vérification DB validée
    code = ''.join(random.choices(string.digits, k=6))
    validation_codes[email] = code  # ⚠️ À remplacer par Redis/DB en production
    print("l'email et le code de message est:", email,   code)

    try:
        print("l'email et le code de message est:", email,   code)
        send_validation_email(email, code)
        print("l'email et le code de message est:", email, code)
        return Response({"success": True, "message": "Code envoyé sur votre email"})
    except Exception as e:
        return Response({"success": False, "error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



@api_view(['POST'])
@authentication_classes([SessionAuthentication])
def check_email_code(request):
    email = request.data.get("email")
    code = request.data.get("code")

    if not email or not code:
        return Response({"valid": False, "error": "Email ou code manquant"}, status=status.HTTP_400_BAD_REQUEST)

    if validation_codes.get(email) == code:
        return Response({"valid": True}, status=status.HTTP_200_OK)
    else:
        return Response({"valid": False, "error": "Code invalide"}, status=status.HTTP_400_BAD_REQUEST)
