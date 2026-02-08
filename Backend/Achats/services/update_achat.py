# app/achats/services/update_achat.py
from decimal import Decimal
from django.db import transaction
from core.models.models_tables import (
    EcrituresComptables,
    LignesEcritures,
    Factures
)

@transaction.atomic
def update_achat_by_id(facture_id, data):

    facture = Factures.objects.select_for_update().get(id=facture_id)

    # 1️⃣ Update facture
    for field in ["montant_ht", "montant_tva", "montant_ttc", "categorie_id"]:
        if field in data:
            setattr(facture, field, data[field])

    facture.save()

    # 2️⃣ Récupérer l’écriture comptable liée à la facture
    ecriture = EcrituresComptables.objects.filter(facture_id=facture_id).first()
    if not ecriture:
        return {"id": facture.id}

    # 3️⃣ Update lignes d’écritures
    lignes = LignesEcritures.objects.filter(id_ecriture=ecriture)

    # 🔹 TVA déductible (4456)
    if "montant_tva" in data:
        lignes.filter(compte_comptable=4456).update(
            debit=facture.montant_tva or Decimal("0.00"),
            credit=Decimal("0.00")
        )

    # 🔹 Achat HT (compte principal ≠ 4456 et ≠ 4411)
    if "montant_ht" in data:
        lignes.exclude(
            compte_comptable__in=[4456, 4411]
        ).update(
            debit=facture.montant_ht or Decimal("0.00"),
            credit=Decimal("0.00")
        )

    # 🔹 Fournisseur (4411) → TTC
    if "montant_ttc" in data:
        lignes.filter(compte_comptable=4411).update(
            credit=facture.montant_ttc or Decimal("0.00"),
            debit=Decimal("0.00")
        )

    return {
        "id": facture.id,
        "montant_ht": facture.montant_ht,
        "montant_tva": facture.montant_tva,
        "montant_ttc": facture.montant_ttc
    }
