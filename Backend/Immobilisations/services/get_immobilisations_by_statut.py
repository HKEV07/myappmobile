from core.models.models_tables import Immobilisations

def get_immobilisations_by_statut(entreprise_id):
    """
    Récupère les immobilisations avec leurs factures et fournisseurs
    pour une entreprise donnée.
    """
    try:
        immobilisations = (
            Immobilisations.objects
            .filter(facture__entreprise_id=entreprise_id)
            .select_related('facture__tiers')  # Optimise les jointures
            .values(
                'id',
                'facture_id',
                'libelle',
                'classe',
                'compte_immobilisation',
                'compte_amortissement',
                'compte_dotation',
                'valeur_origine',
                'date_mise_en_service',
                'duree',
                'methode',
                'exercice_id',
                'statut',
                'facture__montant_ttc',
                'facture__date_facture',
                'facture__numero_facture',
                'facture__tiers__nom',      # fournisseur
                'facture__entreprise_id'
            )
        )
        return list(immobilisations)

    except Exception as e:
        print(f"❌ Erreur lors de la récupération des immobilisations : {e}")
        return []
