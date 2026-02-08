from core.models.models_tables import PlanComptable, CategorieGroupe

def insert_category(nom_categorie, id_groupe, compte_principal):
    try:
        # 1️⃣ Retrieve the PlanComptable entry
        plan = PlanComptable.objects.filter(compte_principal=compte_principal).first()
        if not plan:
            raise Exception("Compte principal not found")

        # 2️⃣ Create the category using correct field names
        categorie_groupe = CategorieGroupe.objects.create(
            nom_categorie=nom_categorie,
            id_groupe_id=id_groupe,          # ✅ use _id suffix when assigning FK by ID
            id_categorie_id=plan.id_categorie  # ✅ same for the PlanComptable FK
        )

        # 3️⃣ Return the new category’s ID
        return categorie_groupe.id_categorie_groupe

    except Exception as e:
        print(f"❌ Erreur lors de l'insertion de la catégorie : {e}")
        return None
