# Backend/Entreprises/views/get_entreprise_details.py
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from Utilisateurs.models import UtilisateursEntreprises, Users
from Entreprises.models import Entreprises
from Entreprises.serializers import EntrepriseSerializer


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_entreprise_details(request, entreprise_id):
    """
    🔹 Récupère les détails complets d'une entreprise si l'utilisateur a accès :
    - Soit propriétaire (Users.entreprise_id == entreprise_id)
    - Soit associé via UtilisateursEntreprises
    - Soit utilisateur cabinet ayant accès à toutes les entreprises du cabinet
    """

    user_email = request.query_params.get('email')
    if not user_email:
        return Response(
            {'success': False, 'error': 'Email utilisateur requis'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        print(f"\n{'='*60}")
        print(f"=== GET ENTREPRISE DETAILS ===")
        print(f"Email: {user_email}")
        print(f"Entreprise ID: {entreprise_id}")
        
        # 🔍 Récupérer l'utilisateur SANS select_related
        user = Users.objects.filter(email=user_email).first()
        if not user:
            print(f"❌ Utilisateur non trouvé: {user_email}")
            return Response(
                {'success': False, 'error': f"Utilisateur non trouvé avec l'email: {user_email}"},
                status=status.HTTP_404_NOT_FOUND
            )

        print(f"✅ Utilisateur trouvé: {user.first_name} {user.last_name}")
        print(f"   - Role: {user.role if hasattr(user, 'role') else 'N/A'}")
        print(f"   - Cabinet ID: {user.cabinet_id if hasattr(user, 'cabinet_id') else 'N/A'}")
        print(f"   - Entreprise ID: {user.entreprise_id}")

        # 🔹 Récupérer l'entreprise
        entreprise = Entreprises.objects.filter(id=entreprise_id).first()
        if not entreprise:
            print(f"❌ Entreprise non trouvée: {entreprise_id}")
            return Response(
                {'success': False, 'error': "Entreprise non trouvée"},
                status=status.HTTP_404_NOT_FOUND
            )

        print(f"✅ Entreprise trouvée: {entreprise.nom}")
        print(f"   - Cabinet ID: {entreprise.cabinet_id if hasattr(entreprise, 'cabinet_id') else 'N/A'}")

        # 🔐 Vérifier les droits d'accès
        has_access = False
        access_reason = ""

        # 1. Vérifier si c'est l'entreprise principale de l'utilisateur
        if user.entreprise_id == entreprise_id:
            has_access = True
            access_reason = "Entreprise principale"
            print(f"✅ Accès accordé: Entreprise principale")

        # 2. Vérifier si l'utilisateur est associé via UtilisateursEntreprises
        elif UtilisateursEntreprises.objects.filter(user_id=user.id, entreprise_id=entreprise_id).exists():
            has_access = True
            access_reason = "Association directe"
            print(f"✅ Accès accordé: Association via UtilisateursEntreprises")

        # 3. Vérifier si l'utilisateur cabinet a accès à cette entreprise du cabinet
        elif hasattr(user, 'cabinet_id') and user.cabinet_id and hasattr(entreprise, 'cabinet_id'):
            if user.cabinet_id == entreprise.cabinet_id:
                has_access = True
                access_reason = "Utilisateur cabinet"
                print(f"✅ Accès accordé: Utilisateur cabinet (Cabinet ID: {user.cabinet_id})")

        if not has_access:
            print(f"❌ Accès refusé")
            return Response(
                {'success': False, 'error': "Accès non autorisé à cette entreprise"},
                status=status.HTTP_403_FORBIDDEN
            )

        # 🔹 Sérialisation + ajout du champ isOwner
        serializer = EntrepriseSerializer(entreprise, context={'request': request})
        data = serializer.data
        data['isOwner'] = (user.entreprise_id == entreprise.id)
        data['access_reason'] = access_reason

        print(f"✅ Données envoyées avec succès")
        print(f"   - isOwner: {data['isOwner']}")
        print(f"   - Access reason: {access_reason}")
        print(f"{'='*60}\n")

        return Response({'success': True, 'data': data}, status=status.HTTP_200_OK)

    except Exception as e:
        import traceback
        print(f"\n❌ EXCEPTION:")
        traceback.print_exc()
        print(f"{'='*60}\n")
        return Response(
            {'success': False, 'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )