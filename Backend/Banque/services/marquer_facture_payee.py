from core.models.models_tables import Factures

def marquer_facture_payee(statu, facture_id: int):
    """
    Met à jour le statut d'une facture via l'ORM Django.
    """
    facture = Factures.objects.filter(id=facture_id).first()

    if not facture:
        print(f"⚠️ Aucune facture trouvée avec l'id {facture_id}")
        return False

    facture.statut = statu
    facture.save(update_fields=["statut"])

    print(f"✅ Facture {facture.id} mise à jour avec statut = {facture.statut}")
    return True
