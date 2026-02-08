from core.models.models_tables import LignesEcritures, EcrituresComptables, Factures

def recuperer_comptes_utilises(entreprise_id):
    """
    Récupère tous les comptes comptables distincts utilisés dans lignes_ecritures
    pour une entreprise donnée.
    """
    comptes_qs = (
        LignesEcritures.objects
        .filter(
            compte_comptable__isnull=False,
            id_ecriture__facture_id__in=Factures.objects.filter(entreprise_id=entreprise_id).values_list('id', flat=True)
        )
        .values_list('compte_comptable', flat=True)
        .distinct()
        .order_by('compte_comptable')
    )

    return list(comptes_qs)
