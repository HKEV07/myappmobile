from core.models.models_tables import Factures
def mettre_facture_en_attente(facture_id: int):
    """
    Met la facture avec l'ID donné en statut 'en_attente'.
    Retourne 200 si succès, None si facture non trouvée ou erreur.
    """
    try:
        updated_count = Factures.objects.filter(id=facture_id).update(statut='en_attente')
        if updated_count == 0:
            print(f"⚠️ Facture avec id {facture_id} non trouvée.")
            return None
        return 200
    except Exception as e:
        print(f"⚠️ Erreur lors de la mise en attente de la facture {facture_id} :", e)
        return None
