from Utilisateurs.models import UtilisateursEntreprises

def assign_user_to_entreprise_with_role(user_id, entreprise_id, role_local):
    try:
        roles_list = [r.strip() for r in role_local.split(",") if r.strip()]
        roles_unique = ",".join(dict.fromkeys(roles_list))

        # Update or create based on existing record
        obj, created = UtilisateursEntreprises.objects.update_or_create(
            user_id=user_id,
            entreprise_id=entreprise_id,
            defaults={'role_local': roles_unique}
        )

        print(f"✅ {'Créé' if created else 'Mis à jour'}: User {user_id} - Entreprise {entreprise_id} ({roles_unique})")
        return True

    except Exception as e:
        print("❌ Erreur ORM assign_user_to_entreprise_with_role:", e)
        return False
