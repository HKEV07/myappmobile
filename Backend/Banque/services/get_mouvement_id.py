from core.models.models_tables import MouvementsBancaires  # adapte le chemin si nécessaire

def get_mouvement_id(id_ent, date_operation, montant, libelle):
    """
    Retourne l'ID du mouvement bancaire à partir de la date, du montant,
    du libellé et de l'entreprise du compte bancaire.
    """
    mouvement = MouvementsBancaires.objects.filter(
        date_operation=date_operation,
        montant=montant,
        libelle=libelle,
        compte_bancaire__entreprise_id=id_ent   # lookup sur la relation
    ).first()

    return mouvement.id if mouvement else None
