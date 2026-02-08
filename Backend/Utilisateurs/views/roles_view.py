from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect
from Utilisateurs.services.assign_user_to_entreprise_with_role import assign_user_to_entreprise_with_role 
from Utilisateurs.services.get_user_roles_for_entreprise import get_user_roles_for_entreprise

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def assign_role(request):
    try:
        # In Django REST Framework, use request.data instead of request.get_json()
        data = request.data
        print(f"[DEBUG] assign_role called with data: {data}")
        
        user_id = data.get('user_id')
        entreprise_id = data.get('entreprise_id')
        print(f"[DEBUG] assign_role called with user_id: {user_id}, entreprise_id: {entreprise_id}")
        role_local = data.get('role_local')

        if not all([user_id, entreprise_id, role_local]):
            # Use Response with appropriate status code, not jsonify
            return Response(
                {"error": "Champs requis : user_id, entreprise_id, role_local"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Assuming you have this function defined somewhere to assign role
        success = assign_user_to_entreprise_with_role(user_id, entreprise_id, role_local)
        if success:
            return Response(
                {"message": f"✅ Rôle '{role_local}' assigné à l'utilisateur {user_id} pour l'entreprise {entreprise_id}."},
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                {"error": "❌ Échec lors de l'assignation du rôle."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    except Exception as e:
        return Response(
            {"error": f"❌ Erreur serveur : {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
        
@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_role(request):
    print(f"[DEBUG] Route /get-role appelée avec les paramètres: {request.query_params}")

    try:
        user_id = request.query_params.get('user_id')
        entreprise_id = request.query_params.get('entreprise_id')

        print(f"[DEBUG] user_id: {user_id}, entreprise_id: {entreprise_id}")

        if not user_id or not entreprise_id:
            return Response({"error": "user_id et entreprise_id sont requis"}, status=status.HTTP_400_BAD_REQUEST)

        role_list = get_user_roles_for_entreprise(user_id, entreprise_id)  # Make sure this returns a list or iterable

        if role_list:
            return Response({"roles": role_list}, status=status.HTTP_200_OK)
        else:
            return Response({"error": "Aucun rôle trouvé"}, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        print(f"[ERROR] Erreur dans get_role: {str(e)}")
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)        
        
        