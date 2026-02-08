from core.models.models_tables import LignesEcritures, EcrituresComptables

def insert_into_table_ligne_ecriture(lignes):
    if not lignes:
        print("⚠️ Aucune ligne à insérer.")
        return False

    id_ecriture = lignes[0]["id_ecriture"]

    # Récupérer l'instance EcrituresComptables
    try:
        ecriture_instance = EcrituresComptables.objects.get(id=id_ecriture)
    except EcrituresComptables.DoesNotExist:
        print(f"❌ Écriture comptable {id_ecriture} introuvable.")
        return False

    # Vérifier si des lignes existent déjà
    if LignesEcritures.objects.filter(id_ecriture=ecriture_instance).exists():
        print(f"⚠️ Lignes déjà existantes pour id_ecriture {id_ecriture}, insertion ignorée.")
        return False

    try:
        lignes_instances = [
            LignesEcritures(
                id_ecriture=ecriture_instance,
                compte_comptable=ligne["compte_comptable"],
                debit=ligne["debit"],
                credit=ligne["credit"],
                tiers_id=ligne["tiers_id"],
                libelle_ligne=ligne["libelle_ligne"]
            )
            for ligne in lignes
        ]

        LignesEcritures.objects.bulk_create(lignes_instances)
        print(f"✅ Lignes insérées avec succès pour id_ecriture {id_ecriture}.")
        return True

    except Exception as e:
        print(f"❌ Erreur lors de l'insertion des lignes : {e}")
        return False
