from core.models.models_tables import Factures # adapte le chemin si besoin

def get_facture_id(id_ent, numero_facture):
    """
    Retourne l'ID de la facture à partir du numéro de facture.
    """
    facture = Factures.objects.filter(
        numero_facture=numero_facture,
        entreprise_id=id_ent
    ).first()

    return facture.id if facture else None
