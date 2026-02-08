# users/views.py
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect
from django.db.models import Q

# 🔥 CORRECTION: Import explicite du modèle Users
from Utilisateurs.models.Users import Users
from Utilisateurs.models.UtilisateursEntreprises import UtilisateursEntreprises
from Entreprises.models.Entreprises import Entreprises
from ..serializers import EntrepriseSerializer


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_entreprises(request):
    """
    Récupère toutes les entreprises liées à un utilisateur :
    - Son entreprise principale (Users.entreprise)
    - Les entreprises associées via UtilisateursEntreprises
    - Toutes les entreprises du cabinet (si l'utilisateur est un utilisateur cabinet)
    """

    user_email = request.query_params.get('email')
    if not user_email:
        return Response(
            {'success': False, 'error': 'Email utilisateur requis'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        # 🔹 Récupérer l'utilisateur SANS select_related (pas de relation 'entreprise')
        user = Users.objects.filter(email=user_email).first()
        if not user:
            return Response(
                {'success': False, 'error': f"Utilisateur non trouvé avec l'email: {user_email}"},
                status=status.HTTP_404_NOT_FOUND
            )

        # 🔹 Construire queryset des entreprises liées
        entreprises_ids = []
        
        # Ajouter l'entreprise principale si elle existe
        if user.entreprise_id:
            entreprises_ids.append(user.entreprise_id)
        
        # Ajouter les entreprises via UtilisateursEntreprises
        autres_entreprises = UtilisateursEntreprises.objects.filter(
            user_id=user.id
        ).values_list('entreprise_id', flat=True)
        
        entreprises_ids.extend(list(autres_entreprises))
        
        # 🔥 FIX: Si l'utilisateur est un ADMIN du cabinet (role='admin' ou 'lecture')
        # -> Ajouter toutes les entreprises du cabinet
        # Si l'utilisateur est un COLLAB -> Ne rendre que les entreprises assignées (déjà via UtilisateursEntreprises)
        if user.cabinet_id and user.role in ['admin', 'lecture']:
            cabinet_entreprises = Entreprises.objects.filter(
                cabinet_id=user.cabinet_id
            ).values_list('id', flat=True)
            entreprises_ids.extend(list(cabinet_entreprises))
        
        # Récupérer les entreprises
        entreprises_qs = Entreprises.objects.filter(
            id__in=entreprises_ids
        ).distinct().order_by('-id')

        # 🔹 Sérialisation avec ajout du champ isOwner
        entreprises_data = []
        for entreprise in entreprises_qs:
            serializer = EntrepriseSerializer(entreprise, context={'request': request})
            data = serializer.data
            # Marquer l'entreprise comme "owner" si c'est l'entreprise principale
            data['isOwner'] = (entreprise.id == user.entreprise_id)
            entreprises_data.append(data)

        return Response({
            'success': True,
            'data': entreprises_data,
            'count': len(entreprises_data)
        }, status=status.HTTP_200_OK)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)