# services/add_ligne_facture.py

from decimal import Decimal
from core.models.models_tables import LignesFactures, Factures

def add_ligne_facture_service(facture_id, data):
    montant_ht = Decimal(data.get("montant_ht", 0))
    taux_tva = Decimal(data.get("taux_tva", 0))

    montant_tva = (montant_ht * taux_tva) / Decimal(100)
    montant_ttc = montant_ht + montant_tva

    facture = Factures.objects.filter(id=facture_id).first()
    if not facture:
        return None

    ligne = LignesFactures.objects.create(
        id_facture=facture,
        compte=data.get("compte"),
        description=data.get("description", ""),
        montant_ht=montant_ht,
        taux_tva=taux_tva,
        montant_tva=montant_tva,
        montant_ttc=montant_ttc,
    )

    return {
        "id_ligne": ligne.id_ligne,
        "id_facture": ligne.id_facture_id,
        "compte": ligne.compte,
        "description": ligne.description,
        "montant_ht": ligne.montant_ht,
        "taux_tva": ligne.taux_tva,
        "montant_tva": ligne.montant_tva,
        "montant_ttc": ligne.montant_ttc,
    }
