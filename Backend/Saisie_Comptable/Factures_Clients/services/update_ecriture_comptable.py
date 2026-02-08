# services/update_ligne_ecriture.py

from core.models.models_tables import LignesEcritures

def update_ligne_by_facture(facture_id, ligne_id, data):
    ligne = (
        LignesEcritures.objects
        .select_related('id_ecriture')
        .filter(
            id=ligne_id,
            id_ecriture__facture_id=facture_id
        )
        .first()
    )

    if not ligne:
        return None

    ligne.compte_comptable = data.get("compte_comptable")
    ligne.libelle_ligne = data.get("libelle_ligne")
    ligne.debit = data.get("debit")
    ligne.credit = data.get("credit")
    ligne.tiers_id = data.get("tiers_id")
    ligne.save()

    return {
        "id": ligne.id,
        "id_ecriture": ligne.id_ecriture_id,
        "compte_comptable": ligne.compte_comptable,
        "libelle_ligne": ligne.libelle_ligne,
        "debit": ligne.debit,
        "credit": ligne.credit,
        "tiers_id": ligne.tiers_id,
    }
