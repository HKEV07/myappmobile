from django.views.decorators.csrf import csrf_protect
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from Categorisation.services.insert_group import insert_group  # adapte selon ton chemin

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def create_group(request):
    """
    Crée un nouveau groupe pour une entreprise.
    JSON attendu : {
        "nom_groupe": "Nom du groupe",
        "entreprise_id": 1
    }
    """
    data = request.data
    group_name = data.get("nom_groupe")
    entreprise_id = data.get("entreprise_id")

    if not group_name or not entreprise_id:
        return Response({"error": "Missing fields"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        group_id = insert_group(group_name, entreprise_id)
        return Response({"message": "Group created", "id_groupe": group_id}, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
