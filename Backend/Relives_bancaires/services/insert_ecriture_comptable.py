from core.models.models_tables import EcrituresComptables

def insert_ecriture_comptable(ecriture_data):
    """
    Insert dans la table ecritures_comptables les informations préparées
    par get_provisional_ecriture_by_id().
    
    Args:
        ecriture_data (dict): Dictionnaire contenant :
            - date_ecriture
            - journal_id
            - libelle
            - status
            - facture_id
            - mouvement_id
    
    Returns:
        EcritureComptable instance ou dict avec message d'erreur.
    """
    try:
        # Vérifier si ecriture_data contient une erreur (exception masquée)
        if isinstance(ecriture_data, dict) and "error" in ecriture_data:
            raise Exception(f"Erreur dans get_provisional_ecriture_by_id: {ecriture_data['error']}")
        
        # Création de l'objet EcritureComptable
        ecriture = EcrituresComptables.objects.create(
            exercice_id=ecriture_data.get("exercice_id"),
            journal_id=ecriture_data.get("journal_id"),
            date_ecriture=ecriture_data.get("date_ecriture"),
            libelle=ecriture_data.get("libelle"),
            status=ecriture_data.get("status"),
            facture_id=ecriture_data.get("facture_id"),
            mouvement_id=ecriture_data.get("mouvement_id"),
            reference=ecriture_data.get("reference")
        )

        return ecriture

    except Exception as e:
        import traceback
        print(f"❌ Erreur insert_ecriture_comptable: {e}")
        print(f"   Traceback: {traceback.format_exc()}")
        raise  # Relever l'exception au lieu de la masquer

