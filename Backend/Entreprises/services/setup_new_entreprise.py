from Entreprises.models import Entreprises
from core.models.models_tables import PlanComptable, PlanComptableTemplate, Groupe, CategorieGroupe

def setup_new_entreprise(new_entreprise_id):
    """
    1️⃣ Copier les comptes depuis plan_comptable_template
    2️⃣ Insérer dans plan_comptable pour la nouvelle entreprise
    3️⃣ Créer tous les groupes et catégories non génériques
    """
    try:
        entreprise = Entreprises.objects.get(id=new_entreprise_id)

        # --- 1️⃣ Copier les comptes
        template_rows = PlanComptableTemplate.objects.all()
        if not template_rows.exists():
            print("⚠️ Aucun compte trouvé dans le template plan_comptable_template.")
            return

        plan_ids = {}
        for row in template_rows:
            plan = PlanComptable.objects.create(
                libelle_affiche=row.libelle_affiche,
                compte_principal=row.compte_principal,
                affichage_interface=bool(row.affichage_interface),
                classe=row.classe,
                entreprise=entreprise
            )
            plan_ids[row.libelle_affiche] = plan.id_categorie

        # --- 2️⃣ Créer tous les groupes et catégories
        groupe_cache = {}

        for row in template_rows:
            nom_groupe = row.nom_groupe
            nom_categorie = row.nom_categorie
            libelle_affiche = row.libelle_affiche

            if not nom_groupe or nom_groupe.startswith("groupe-"):
                continue

            # Vérifier si le groupe existe déjà
            if nom_groupe in groupe_cache:
                groupe_obj = groupe_cache[nom_groupe]
            else:
                groupe_obj, created = Groupe.objects.get_or_create(
                    nom_groupe=nom_groupe,
                    entreprise=entreprise
                )
                groupe_cache[nom_groupe] = groupe_obj

            # Créer la catégorie si elle n'existe pas et n'est pas générique
            if nom_categorie and not nom_categorie.startswith("categorie-"):
                CategorieGroupe.objects.get_or_create(
                    nom_categorie=nom_categorie,
                    id_groupe=groupe_obj,
                    id_categorie_id=plan_ids.get(libelle_affiche)
                )

        print("✅ Plan comptable copié et tous les groupes/catégories créés")

    except Entreprises.DoesNotExist:
        print(f"❌ Entreprise avec ID {new_entreprise_id} introuvable")
    except Exception as e:
        print("❌ Erreur lors de setup_new_entreprise :", e)
