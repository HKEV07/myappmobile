from core.models.models_tables import CategorieGroupe

def delete_categorie_by_id(id_categorie_groupe, entreprise_id):
    """
    Supprime une catégorie si elle appartient à un groupe de l'entreprise.
    Retourne True si supprimée, False sinon.
    """
    deleted, _ = CategorieGroupe.objects.filter(
        id_categorie_groupe=id_categorie_groupe,
        id_groupe__entreprise_id=entreprise_id
    ).delete()
    
    return deleted > 0
