from django.views.decorators.csrf import csrf_protect
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from Categorisation.services.insert_category import insert_category  # adapte selon ton chemin

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def create_category(request):
    """
    Crée une nouvelle catégorie pour un groupe donné.
    JSON attendu : {
        "nom_categorie": "Nom de la catégorie",
        "id_groupe": 1,
        "compte_principal": "101 - Banque"
    }
    """
    data = request.data
    nom_categorie = data.get("nom_categorie")
    group_id = data.get("id_groupe")
    compte_principal_raw = data.get("compte_principal")

    if not compte_principal_raw:
        return Response({"error": "Missing compte_principal"}, status=status.HTTP_400_BAD_REQUEST)

    compte_principal = compte_principal_raw.split(" - ")[0].strip()

    if not nom_categorie or not group_id or not compte_principal:
        return Response({"error": "Missing fields"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        cat_id = insert_category(nom_categorie, group_id, compte_principal)
        return Response({"message": "Category created", "id_categorie_new": cat_id}, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
