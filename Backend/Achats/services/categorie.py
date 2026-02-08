from core.models.models_tables import PlanComptable

def get_categorie_id_by_libelle(libelle_affiche, entreprise_id):
    """
    Récupère categorie_id depuis la table PlanComptable 
    selon libelle_affiche et entreprise_id.
    """
    try:
        plan = (
            PlanComptable.objects
            .filter(libelle_affiche=libelle_affiche, entreprise_id=entreprise_id)
            .values_list("id_categorie", flat=True)
            .first()
        )
        return plan
    except Exception as e:
        print(f"❌ Erreur récupération categorie_id : {e}")
        return None


def get_compte_principal_by_categorie_id(categorie_id):
    """
    Récupère le compte_principal associé à une catégorie 
    depuis la table PlanComptable.
    """
    try:
        compte = (
            PlanComptable.objects
            .filter(id_categorie=categorie_id)
            .values_list("compte_principal", flat=True)
            .first()
        )
        return compte
    except Exception as e:
        print(f"❌ Erreur récupération compte_principal : {e}")
        return None
