from core.models.models_tables import Groupe
def get_groups_by_entreprise(entreprise_id):
    """
    Retourne la liste des groupes pour une entreprise.
    """
    return Groupe.objects.filter(entreprise_id=entreprise_id).values('id_groupe', 'nom_groupe')
