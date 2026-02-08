from core.models.models_tables import Groupe
def insert_group(group_name, entreprise_id):
    try:
        groupe = Groupe.objects.create(
            nom_groupe=group_name,
            entreprise_id=entreprise_id
        )
        return groupe.id  # returns id_groupe
    except Exception as e:
        print(f"❌ Erreur lors de l'insertion du groupe : {e}")
        return None