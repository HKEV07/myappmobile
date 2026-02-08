from django.db import transaction
from core.models.models_tables import PaiementsFactures, Factures, MouvementsBancaires

def delete_paiement_facture(paiement_id: int):
    facture_id, mouvement_bancaire_id = None, None
    try:
        paiement = PaiementsFactures.objects.filter(id=paiement_id).first()
        if not paiement:
            return None, None

        facture_id = paiement.facture.id if paiement.facture else None
        mouvement_bancaire_id = paiement.mouvement_bancaire.id if paiement.mouvement_bancaire else None

        with transaction.atomic():
            paiement.delete()

        return facture_id, mouvement_bancaire_id
    except Exception as e:
        print("Erreur :", e)
        return None, None
