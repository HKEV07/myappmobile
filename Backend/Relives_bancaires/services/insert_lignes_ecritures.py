from core.models.models_tables import LignesEcritures

def insert_lignes_ecritures(lignes):
    """
    Insert a list of accounting lines into the 'lignes_ecritures' table using Django ORM.
    Each item in lignes should be a dict with keys:
    id_ecriture, compte_comptable, libelle_ligne, debit, credit, tiers_id
    """
    if not lignes:
        print("⚠️ Aucun ligne à insérer.")
        return

    try:
        # Vérifier si lignes est un dict avec 'error' (exception masquée)
        if isinstance(lignes, dict) and "error" in lignes:
            raise Exception(f"Erreur dans generate_ecritures: {lignes['error']}")
        
        # Préparer les objets à créer
        lignes_objects = [
            LignesEcritures(
                id_ecriture_id=ligne["id_ecriture"],
                compte_comptable=ligne["compte_comptable"],
                libelle_ligne=ligne["libelle_ligne"],
                debit=ligne["debit"],
                credit=ligne["credit"],
                tiers_id=ligne["tiers_id"]
            )
            for ligne in lignes
        ]

        # Insertion en batch pour optimiser
        LignesEcritures.objects.bulk_create(lignes_objects)
        print(f"✅ {len(lignes)} lignes insérées avec succès dans 'lignes_ecritures'.")
        return True

    except Exception as e:
        print("❌ Erreur lors de l'insertion lignes ecritures:", e)
