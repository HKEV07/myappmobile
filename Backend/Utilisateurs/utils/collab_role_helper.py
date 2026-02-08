"""
Utilitaires pour vérifier les droits des collaborateurs sur les entreprises
"""

def has_role_in_entreprise(user_obj, entreprise_id: int, required_role: str) -> bool:
    """
    Vérifie si un utilisateur a un rôle spécifique dans une entreprise
    
    Args:
        user_obj: L'objet utilisateur
        entreprise_id: L'ID de l'entreprise
        required_role: Le rôle à vérifier (ex: 'admin', 'comptables', 'client')
    
    Returns:
        True si l'utilisateur a le rôle, False sinon
    """
    from Utilisateurs.models.UtilisateursEntreprises import UtilisateursEntreprises as UtilisateurEntreprise
    
    try:
        assignation = UtilisateurEntreprise.objects.filter(
            user=user_obj,
            entreprise_id=entreprise_id
        ).first()
        
        if not assignation:
            return False
        
        roles = [r.strip().lower() for r in assignation.role_local.split(',')]
        return required_role.lower() in roles
    except Exception as e:
        print(f"❌ Erreur lors de la vérification des rôles: {e}")
        return False


def can_manipulate_both_panels(user_obj, entreprise_id: int) -> bool:
    """
    Vérifie si l'utilisateur peut manipuler les deux volets (client et comptable)
    - Admin global: OUI
    - Collab avec 'admin' dans role_local: OUI
    - Autres: NON
    
    Args:
        user_obj: L'objet utilisateur
        entreprise_id: L'ID de l'entreprise
    
    Returns:
        True si l'utilisateur peut manipuler les deux volets, False sinon
    """
    # Admin global a tous les droits
    if getattr(user_obj, 'role', '').lower() == 'admin':
        return True
    
    # Collab doit avoir 'admin' dans son role_local
    if getattr(user_obj, 'role', '').lower() == 'collab':
        return has_role_in_entreprise(user_obj, entreprise_id, 'admin')
    
    return False


def get_roles_list(role_local: str) -> list:
    """
    Convertit role_local en liste de rôles
    
    Args:
        role_local: String au format "admin,comptable,client"
    
    Returns:
        Liste des rôles
    """
    if not role_local:
        return []
    return [r.strip() for r in role_local.split(',') if r.strip()]
