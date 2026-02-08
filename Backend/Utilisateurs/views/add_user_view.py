from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
import bcrypt
from Utilisateurs.utils.email_sender import send_welcome_email 
from .email_validation_view import validation_codes  # Your shared dict
from django.views.decorators.csrf import csrf_protect
from Utilisateurs.models import Users, UtilisateursEntreprises
from Entreprises.models import Entreprises

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def add_user(request):
    current_user = request.user
    print("DEBUG current_user:", current_user)

    try:
        entreprise_id = getattr(current_user, "entreprise_id", None)
        ue = UtilisateursEntreprises.objects.filter(user_id=current_user.id, entreprise_id=entreprise_id).first()
        role_local = ue.role_local if ue else ""
        roles = list(set(r.strip() for r in role_local.split(",") if r.strip()))
        print("DEBUG roles list from DB:", roles)

        if "admin" not in roles:
            print("❌ Accès refusé : utilisateur sans droit d'ajout")
            return Response({
                "error": "Accès non autorisé",
                "current_user_role_local": role_local,
                "roles_list": roles
            }, status=status.HTTP_403_FORBIDDEN)

        data = request.data
        user_email = data.get('email')
        submitted_code = data.get('validation_code')

        if user_email not in validation_codes or validation_codes[user_email] != submitted_code:
            return Response({"error": "Code de validation incorrect ou manquant"}, status=status.HTTP_403_FORBIDDEN)

        required_fields = ['first_name', 'last_name', 'email', 'entreprise_id', 'role', 'password']
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return Response({"error": f"Champs manquants : {', '.join(missing_fields)}"}, status=status.HTTP_400_BAD_REQUEST)

        # Hash the password
        hashed_password = bcrypt.hashpw(data['password'].encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

        user, created = Users.objects.get_or_create(
            email=data['email'],
            defaults={
                'first_name': data['first_name'],
                'last_name': data['last_name'],
                'password': hashed_password,
                'entreprise_id': data['entreprise_id'],
                'must_change_password': data.get('must_change_password', False)
            }
        )

        if not created:
            # Optionally, update fields if user exists
            user.first_name = data['first_name']
            user.last_name = data['last_name']
            user.password = hashed_password
            user.entreprise_id = data['entreprise_id']
            user.must_change_password = data.get('must_change_password', False)
            user.save()

        # Send welcome email
        try:
            send_welcome_email(data['email'], data['first_name'], data['password'])
        except Exception as e:
            print("⚠️ Erreur envoi email :", e)

        # Assign role
        ue_obj, _ = UtilisateursEntreprises.objects.update_or_create(
            user_id=user.id,
            entreprise_id=data['entreprise_id'],
            defaults={'role_local': data['role']}
        )

        return Response({
            "success": True,
            "message": f"Utilisateur {'créé' if created else 'existant'} et rôle assigné.",
            "user_id": user.id,
            "added_by": current_user.email
        })

    except Exception as e:
        print("❌ Erreur ajout utilisateur :", e)
        return Response({"error": "Erreur serveur"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
