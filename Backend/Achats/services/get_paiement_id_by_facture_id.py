from core.models.models_tables import PaiementsFactures

def get_paiement_id_by_facture_id(id_facture):
    """
    Récupère l'ID du paiement associé à une facture via l'ORM.
    """
    try:
        paiement_id = (
            PaiementsFactures.objects
            .filter(facture_id=id_facture)
            .values_list("id", flat=True)
            .first()
        )
        return paiement_id
    except Exception as e:
        print("❌ Erreur lors de la récupération du paiement (ORM):", e)
        return None
