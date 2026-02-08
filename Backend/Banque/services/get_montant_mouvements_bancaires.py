from core.models.models_tables import MouvementsBancaires  # adapte le chemin selon ton app

def get_montant_mouvements_bancaires(id_m: int):
    """
    Récupère uniquement le montant d’un mouvement bancaire spécifique.
    """
    try:
        montant = (
            MouvementsBancaires.objects
            .filter(id=id_m)
            .values_list("montant", flat=True)
            .first()
        )

        if montant is not None:
            print(f"✅ Montant récupéré pour le mouvement {id_m} : {montant}")
            return float(montant)
        else:
            print(f"❌ Aucun mouvement trouvé avec l'ID {id_m}")
            return None

    except Exception as e:
        print("❌ Erreur lors de la récupération du montant :", e)
        return None
