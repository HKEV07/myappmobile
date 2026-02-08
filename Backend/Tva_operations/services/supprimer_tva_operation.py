from Tva_operations.models import TvaOperations

def supprimer_tva_operation(facture_id: int, societe_id: int) -> bool:
    """
    Supprime une ligne de TVAOperation correspondant à un facture_id et societe_id.

    :return: True si une ou plusieurs lignes ont été supprimées, False sinon
    """
    try:
        deleted_count, _ = TvaOperations.objects.filter(
            facture_id=facture_id,
            societe_id=societe_id
        ).delete()

        if deleted_count > 0:
            print(f"✅ {deleted_count} ligne(s) supprimée(s) pour facture_id={facture_id} et societe_id={societe_id}")
            return True
        else:
            print(f"⚠️ Aucune ligne trouvée pour facture_id={facture_id} et societe_id={societe_id}")
            return False

    except Exception as e:
        print("❌ Erreur lors de la suppression :", e)
        return False
