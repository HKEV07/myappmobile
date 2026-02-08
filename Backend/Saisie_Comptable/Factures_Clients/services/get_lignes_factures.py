# services/get_lignes_factures.py

from core.models.models_tables import LignesFactures

def get_lignes_factures(id_facture):
    return list(
        LignesFactures.objects
        .filter(id_facture_id=id_facture)
        .values(
            "id_ligne",
            "id_facture_id",
            "compte",
            "description",
            "montant_ht",
            "taux_tva",
            "montant_tva",
            "montant_ttc",
        )
    )
