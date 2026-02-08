from django.db import connection
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect
from Utilisateurs.models import Users
from Entreprises.models import Entreprises

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_entreprise_info(request, entreprise_id):
    """
    Récupérer les informations d'une entreprise par son ID
    """
    try:
        current_user = request.user
        print(f"Utilisateur connecté: {current_user.email}")
        print(f"Demande d'informations pour l'entreprise ID: {entreprise_id}")

        # 🔹 Étape 1 : Vérifier que l'utilisateur existe
        user = Users.objects.filter(email=current_user.email).first()
        if not user:
            return Response({
                'success': False,
                'message': 'Utilisateur introuvable'
            }, status=status.HTTP_404_NOT_FOUND)

        # 🔹 Étape 2 : Vérifier que l'utilisateur a accès à cette entreprise
        # Cas 1: L'utilisateur est assigné directement à l'entreprise (client)
        # Cas 2: L'utilisateur est admin cabinet (entreprise_id=NULL) - accès à toutes les entreprises du cabinet
        # Cas 3: L'utilisateur est admin global (entreprise_id=NULL, cabinet_id=NULL)
        if user.entreprise_id and int(user.entreprise_id) != int(entreprise_id):
            # L'utilisateur est associé à une entreprise différente
            return Response({
                'success': False,
                'message': 'Accès non autorisé à cette entreprise'
            }, status=status.HTTP_403_FORBIDDEN)

        # 🔹 Étape 3 : Récupérer les informations de l'entreprise
        entreprise = Entreprises.objects.filter(id=int(entreprise_id)).first()
        if not entreprise:
            return Response({
                'success': False,
                'message': 'Entreprise non trouvée'
            }, status=status.HTTP_404_NOT_FOUND)

        # 🔹 Étape 4 : Préparer les données
        entreprise_data = {
            'id': entreprise.id,
            'nom': entreprise.nom,
            'adresse': entreprise.adresse,
            'telephone': entreprise.telephone,
            'email': entreprise.email,
            'date_creation': entreprise.date_creation.strftime('%Y-%m-%d') if entreprise.date_creation else None,
            'workspace': getattr(entreprise, 'workspace', None),
            'rib': getattr(entreprise, 'rib', None),
            'ice': getattr(entreprise, 'ice', None),
            'rc': getattr(entreprise, 'rc', None),
            'tp': getattr(entreprise, 'tp', None),
            'code_swift': getattr(entreprise, 'code_swift', None),
            'id_fiscale': getattr(entreprise, 'id_fiscale', None),
        }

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
            'message': f'Erreur serveur: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
