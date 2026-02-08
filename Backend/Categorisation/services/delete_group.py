from core.models.models_tables import Groupe, CategorieGroupe

def delete_group_by_name(nom_groupe, entreprise_id):
    """
    Supprime un groupe et ses catégories associées.
    Retourne True si le groupe a été supprimé, False sinon.
    """
    try:
        groupe = Groupe.objects.get(nom_groupe=nom_groupe, entreprise_id=entreprise_id)
        # Supprimer toutes les catégories associées
        CategorieGroupe.objects.filter(id_groupe=groupe).delete()
        # Supprimer le groupe
        groupe.delete()
        return True
    except Groupe.DoesNotExist:
        return False
