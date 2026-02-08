from Utilisateurs.models.UtilisateursEntreprises import UtilisateursEntreprises
from Utilisateurs.models.Users import Users as User

def get_user_roles_for_entreprise(user_identifier, entreprise_id):
    """
    Récupère les rôles d'un utilisateur pour une entreprise donnée.
    user_identifier peut être soit un ID (int) soit un email (str)
    """
    try:
        print(f"[DEBUG] get_user_roles_for_entreprise appelé avec:")
        print(f"  - user_identifier: {user_identifier} (type: {type(user_identifier)})")
        print(f"  - entreprise_id: {entreprise_id}")
        
        # Si user_identifier est un email, récupérer l'ID
        if isinstance(user_identifier, str) and '@' in user_identifier:
            print(f"[DEBUG] user_identifier est un email, recherche de l'utilisateur...")
            try:
                user = User.objects.get(email=user_identifier)
                user_id = user.id
                print(f"[DEBUG] Utilisateur trouvé: ID={user_id}, Email={user.email}")
            except User.DoesNotExist:
                print(f"[ERROR] Aucun utilisateur trouvé avec l'email: {user_identifier}")
                return []
        else:
            user_id = user_identifier
            print(f"[DEBUG] Utilisation directe de user_id: {user_id}")
        
        # Récupérer la relation utilisateur-entreprise
        relation = UtilisateursEntreprises.objects.filter(
            user_id=user_id,
            entreprise_id=entreprise_id
        ).first()
        
        print(f"[DEBUG] Recherche relation pour user_id={user_id}, entreprise_id={entreprise_id}")
        
        if relation:
            roles = relation.get_roles_list()
            print(f"[DEBUG] Relation trouvée! Roles: {roles}")
            return roles
        else:
            print(f"[DEBUG] Aucune relation trouvée pour user_id={user_id}, entreprise_id={entreprise_id}")
            
            # Debug: Afficher toutes les relations de cet utilisateur
            all_relations = UtilisateursEntreprises.objects.filter(user_id=user_id)
            print(f"[DEBUG] Relations existantes pour user_id={user_id}:")
            for rel in all_relations:
                print(f"  - Entreprise {rel.entreprise_id}: {rel.role_local}")
            
            return []

    except Exception as e:
        print(f"❌ Erreur ORM get_user_roles_for_entreprise: {e}")
        import traceback
        traceback.print_exc()
        return []