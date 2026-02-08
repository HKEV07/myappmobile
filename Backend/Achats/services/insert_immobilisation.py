from core.models.models_tables import Immobilisations

def insert_immobilisation(facture_id, libelle, compte_immobilisation=None):
    """
    Insère une nouvelle ligne dans la table 'immobilisations' avec statut = 'En attente' (version ORM).
    """
    try:
        Immobilisations.objects.create(
            facture_id=facture_id,
            libelle=libelle,
            classe=None,
            compte_immobilisation=compte_immobilisation,
            compte_amortissement=None,
            compte_dotation=None,
            valeur_origine=None,
            date_mise_en_service=None,
            duree=None,
            methode=None,
            exercice_id=None,
            statut="En attente",
        )
        print(f"✅ Immobilisation ajoutée pour la facture {facture_id}.")
        return True
    except Exception as e:
        print(f"❌ Erreur lors de l'insertion dans immobilisations (ORM) : {e}")
        return False
