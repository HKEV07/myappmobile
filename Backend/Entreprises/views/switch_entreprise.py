# users/views.py
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.views.decorators.csrf import csrf_protect
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from Utilisateurs.models.Users import Users
from Utilisateurs.models import UtilisateursEntreprises
from Entreprises.models import Entreprises


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def switch_entreprise(request, entreprise_id):
    """
    🔄 Switch vers une autre entreprise (CSRF/session auth)
    """
    try:
        # 🔹 Récupérer le user (sans select_related car entreprise_id n'est pas une ForeignKey)
        user = Users.objects.filter(email=request.user.email).first()
        if not user:
            return Response({
                "success": False,
                "error": f"Utilisateur non trouvé avec l'email: {request.user.email}"
            }, status=status.HTTP_404_NOT_FOUND)

        # 🔹 Vérifier l'accès à l'entreprise cible
        has_access = False
        role_local = None
        
        # Admin global a accès à toutes les entreprises
        if user.role == 'admin':
            has_access = True
        # Collab doit avoir une assignation et 'admin' dans role_local pour manipuler
        elif user.role == 'collab':
            assignation = UtilisateursEntreprises.objects.filter(
                user_id=user.id,
                entreprise_id=entreprise_id
            ).first()
            if assignation:
                roles = [r.strip().lower() for r in assignation.role_local.split(',')]
                if 'admin' in roles:
                    has_access = True
                    role_local = assignation.role_local
        # User avec entreprise_id direct
        elif user.entreprise_id == entreprise_id:
            has_access = True
        
        if not has_access:
            return Response({
                "success": False,
                "error": f"Accès non autorisé à l'entreprise {entreprise_id}. Vous devez avoir le rôle 'Admin' dans cette entreprise."
            }, status=status.HTTP_403_FORBIDDEN)

        # 🔹 Récupérer l'entreprise cible
        entreprise = Entreprises.objects.filter(id=entreprise_id).first()
        if not entreprise:
            return Response({
                "success": False,
                "error": f"Entreprise {entreprise_id} non trouvée"
            }, status=status.HTTP_404_NOT_FOUND)

        # 🔹 Mettre à jour l'entreprise active dans la DB
        user.entreprise_id = entreprise.id
        user.save(update_fields=['entreprise_id'])

        # 🔹 Déterminer si c'est l'entreprise propre
        is_owner = (user.entreprise_id == entreprise.id)
        
        # 🔐 Récupérer le role_local si c'est un collaborateur
        role_local = None
        if user.role == 'collab':
            assignation = UtilisateursEntreprises.objects.filter(
                user_id=user.id,
                entreprise_id=entreprise_id
            ).first()
            if assignation:
                role_local = assignation.role_local

        # 🔹 Préparer la réponse
        response_data = {
            "success": True,
            "message": f"Basculé vers {entreprise.nom}",
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role,
                "denomination": entreprise.nom,
                "entreprise_id": entreprise.id,
                "must_change_password": user.must_change_password,
                "role_local": role_local,  # 🔐 Ajouter le rôle local
            },
            "entreprise": {
                "id": entreprise.id,
                "nom": entreprise.nom,
                "ice": entreprise.ice or "",
                "creation": str(entreprise.date_creation) if entreprise.date_creation else "",
                "isOwner": is_owner
            }
        }

        return Response(response_data, status=status.HTTP_200_OK)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
