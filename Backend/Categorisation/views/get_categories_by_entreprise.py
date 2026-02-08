from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from Categorisation.services.get_categories_by_entreprise import get_categories_by_entreprise

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_categories_by_group(request):
    """
    Récupère toutes les catégories d'une entreprise avec info groupe et compte principal.
    Paramètre GET attendu : entreprise_id
    """
    entreprise_id = request.query_params.get('entreprise_id')
    if not entreprise_id:
        return Response({"error": "Missing entreprise_id"}, status=400)

    try:
        entreprise_id = int(entreprise_id)
    except ValueError:
        return Response({"error": "Invalid entreprise_id"}, status=400)

    try:
        categories = list(get_categories_by_entreprise(entreprise_id))
        # On renomme les clés pour coller à ton front si nécessaire
        category_list = [
            {
                "id_categorie_groupe": c['id_categorie_groupe'],
                "nom_categorie": c['nom_categorie'],
                "compte_principal": c['id_categorie__compte_principal'],
                "libelle_affiche": c['id_categorie__libelle_affiche'],
                "nom_groupe": c['id_groupe__nom_groupe']
            } for c in categories
        ]
        return Response(category_list, status=200)
    except Exception as e:
        return Response({"error": str(e)}, status=500)
