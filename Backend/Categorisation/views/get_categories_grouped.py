from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from core.models.models_tables import CategorieGroupe

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_categories_grouped(request):
    entreprise_id = request.query_params.get('entreprise_id')
    if not entreprise_id:
        return Response({"error": "entreprise_id est requis"}, status=400)

    # Récupérer toutes les catégories avec les relations nécessaires
    categories_qs = CategorieGroupe.objects.select_related('id_groupe', 'id_categorie') \
        .filter(id_groupe__entreprise_id=entreprise_id) \
        .order_by('id_groupe__nom_groupe', 'id_categorie__libelle_affiche')

    grouped_categories = {}
    for cat in categories_qs:
        nom_groupe = cat.id_groupe.nom_groupe
        libelle_affiche = cat.id_categorie.libelle_affiche if cat.id_categorie else None
        nom_categorie = cat.nom_categorie

        if nom_groupe not in grouped_categories:
            grouped_categories[nom_groupe] = []

        if libelle_affiche:
            grouped_categories[nom_groupe].append({
                "display": nom_categorie,       # pour l'affichage
                "value": libelle_affiche,       # valeur envoyée
                "nom_categorie": nom_categorie  # référence
            })

    return Response({"categories": grouped_categories})
