from core.models.models_tables import CategorieGroupe

def update_categorie_name(id_categorie_groupe, nom_categorie):
    """
    Met à jour le nom d'une catégorie.
    Retourne True si la catégorie a été mise à jour, False sinon.
    """
    updated = CategorieGroupe.objects.filter(
        id_categorie_groupe=id_categorie_groupe
    ).update(nom_categorie=nom_categorie)
    
    return updated > 0
