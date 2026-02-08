# services/delete_ligne_ecriture.py

from core.models.models_tables import LignesEcritures

def delete_ligne_by_facture(ligne_id):
    ligne = LignesEcritures.objects.filter(id=ligne_id).first()
    if not ligne:
        return None

    deleted_id = ligne.id
    ligne.delete()
    return {"id": deleted_id}
