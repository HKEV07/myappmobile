from core.models.models_tables import AmortissementsPrevisionnels

def get_amortissement_by_immobilisation(immobilisation_id):
    """
    Récupère tous les amortissements prévisionnels pour une immobilisation donnée.
    """
    amortissements = (
        AmortissementsPrevisionnels.objects
        .filter(immobilisation_id=immobilisation_id)
        .order_by('date_echeance')
        .values(
            'id', 
            'date_echeance', 
            'montant', 
            'cumule', 
            'valeur_nette', 
            'exercice_id', 
            'statut'
        )
    )
    
    return list(amortissements)
