from core.models.models_tables import Factures

def get_montant_factures(id_f: int):
    """
    Récupère le montant TTC d'une facture spécifique via l'ORM Django.
    """
    try:
        facture = Factures.objects.filter(id=id_f).values_list("montant_ttc", flat=True).first()

        if facture is not None:
            print("✅ Montant TTC récupéré :", facture)
            return facture
        else:
            print("❌ Aucune facture trouvée avec cet ID :", id_f)
            return None

    except Exception as e:
        print("❌ Erreur lors de la récupération du montant TTC :", e)
        return None
