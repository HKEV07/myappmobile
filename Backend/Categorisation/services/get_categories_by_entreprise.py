from core.models.models_tables import CategorieGroupe

def get_categories_by_entreprise(entreprise_id):
    """
    Retourne la liste des catégories avec info groupe et plan comptable pour une entreprise.
    """
    return CategorieGroupe.objects.filter(
        id_groupe__entreprise_id=entreprise_id
    ).select_related('id_groupe', 'id_categorie').values(
        'id_categorie_groupe',
        'nom_categorie',
        'id_categorie__compte_principal',
        'id_categorie__libelle_affiche',
        'id_groupe__nom_groupe'
    )
