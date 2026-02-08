from core.models.models_tables import Factures, EcrituresComptables, LignesEcritures

def get_lignes_by_facture_achat(facture_id):
    """
    Récupère les lignes d'écritures associées à une facture d'achat
    dont le journal_id = 1.
    """

    lignes = (
        LignesEcritures.objects
        .filter(
            id_ecriture__facture_id=facture_id,   # JOIN ecritures_comptables ON ec.facture_id = f.id
            id_ecriture__journal_id=1            # AND ec.journal_id = 1
        )
        .values(
            "id",
            "id_ecriture",
            "compte_comptable",
            "libelle_ligne",
            "debit",
            "credit",
            "tiers_id"
        )
    )

    return list(lignes)
