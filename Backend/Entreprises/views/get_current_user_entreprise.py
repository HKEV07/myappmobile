from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect
from Entreprises.models import Entreprises  # adjust if different
from Utilisateurs.models import Users       # adjust if different


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_current_user_entreprise(request):
    """
    ✅ Récupère les informations de l'entreprise associée à l'utilisateur connecté (ORM version corrigée)
    """
    try:
        current_user = request.user
        print(f"Récupération entreprise pour utilisateur: {current_user.email}")

        # Étape 1 : Vérifier que l'utilisateur existe
        user = Users.objects.select_related('entreprise').filter(email=current_user.email).first()
        if not user:
            return Response({
                'success': False,
                'message': "Utilisateur introuvable"
            }, status=status.HTTP_404_NOT_FOUND)

        # Étape 2 : Récupérer l'entreprise liée
        entreprise = user.entreprise
        if not entreprise:
            return Response({
                'success': False,
                'message': "Aucune entreprise associée à cet utilisateur"
            }, status=status.HTTP_404_NOT_FOUND)

        # Étape 3 : Préparer les données
        entreprise_data = {
            'id': entreprise.id,
            'nom': entreprise.nom,
            'adresse': getattr(entreprise, 'adresse', None),
            'telephone': getattr(user, 'phone', None),
            'email': user.email,
            'date_creation': entreprise.date_creation.strftime('%Y-%m-%d') if entreprise.date_creation else None,
            'workspace': getattr(entreprise, 'workspace', None),
            'rib': getattr(entreprise, 'rib', None),
            'ice': getattr(entreprise, 'ice', None),
            'rc': getattr(entreprise, 'rc', None),
            'tp': getattr(entreprise, 'tp', None),
            'code_swift': getattr(entreprise, 'code_swift', None),
            'id_fiscale': getattr(entreprise, 'id_fiscale', None),
        }

        # Étape 4 : Retourner la réponse
        return Response({
            'success': True,
            'data': entreprise_data,
            'message': 'Informations entreprise récupérées avec succès'
        }, status=status.HTTP_200_OK)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({
            'success': False,
            'message': f"Erreur serveur: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
