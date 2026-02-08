from core.models.models_tables import PlanComptable
def get_comptes_principaux_by_entreprise(entreprise_id):
    """
    Retourne la liste des comptes principaux pour une entreprise.
    """
    return PlanComptable.objects.filter(entreprise_id=entreprise_id)\
        .values('compte_principal', 'libelle_affiche')
