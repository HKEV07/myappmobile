from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_protect

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def change_password(request):
    try:
        data = request.data
        user_id = data.get("user_id")
        old_password = data.get("old_password")
        new_password = data.get("new_password")

        if not all([user_id, old_password, new_password]):
            return Response(
                {"error": "Champs manquants"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = request.user
        if str(user.id) != str(user_id):
            return Response(
                {"error": "Accès non autorisé"},
                status=status.HTTP_403_FORBIDDEN
            )

        if not check_password(old_password, user.password):
            return Response(
                {"error": "Ancien mot de passe incorrect"},
                status=status.HTTP_403_FORBIDDEN
            )

        user.password = make_password(new_password)
        # Si le champ existe :
        if hasattr(user, "profile") and hasattr(user.profile, "must_change_password"):
            user.profile.must_change_password = False
            user.profile.save()

        user.save()

        return Response(
            {
                "success": True,
                "message": "Mot de passe modifié avec succès",
                "user": user.email
            },
            status=status.HTTP_200_OK
        )

    except User.DoesNotExist:
        return Response(
            {"error": "Utilisateur non trouvé"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        print("Erreur lors du changement de mot de passe :", str(e))
        return Response(
            {"error": "Erreur serveur"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
