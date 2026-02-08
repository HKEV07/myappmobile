
from Utilisateurs.models import Users

from Utilisateurs.models import Users
from Entreprises.models import Entreprises as Entreprise  # si nécessaire
# from cabinets.models import Cabinet
from django.db.models import Q
from cabinet.models import Cabinet

def get_user_by_email(email):
    try:
        # On ne select plus 'entreprise', on peut récupérer le cabinet si besoin
        user_obj = Users.objects.filter(email=email).first()

        if not user_obj:
            print("[INFO] Aucun utilisateur trouvé avec cet email.")
            return None


        # Récupérer le cabinet lié (par clé étrangère ou par email si champ cabinet_id vide)
        cabinet = getattr(user_obj, 'cabinet', None)
        cabinet_id = getattr(cabinet, 'id', None) if cabinet else None
        # Si pas de cabinet_id mais l'email correspond à un cabinet, on récupère ce cabinet
        if not cabinet_id:
            cabinet_obj = Cabinet.objects.filter(email=email).first()
            if cabinet_obj:
                cabinet = cabinet_obj
                cabinet_id = cabinet_obj.id

        # Récupérer le premier entreprise_id lié à l'utilisateur (via UtilisateursEntreprises)
        from Utilisateurs.models import UtilisateursEntreprises
        utilisateur_entreprise = UtilisateursEntreprises.objects.filter(user=user_obj).first()
        entreprise_id = utilisateur_entreprise.entreprise.id if utilisateur_entreprise and utilisateur_entreprise.entreprise else None
        
        # 🔐 Récupérer le role_local si le collaborateur a une assignation
        role_local = utilisateur_entreprise.role_local if utilisateur_entreprise else None

        user = {
            "id": user_obj.id,
            "first_name": user_obj.first_name,
            "last_name": user_obj.last_name,
            "email": user_obj.email,
            "phone": getattr(user_obj, 'phone', None),
            "hashed_password": user_obj.password,
            "denomination": getattr(cabinet, 'nom', None),  # ancien 'entreprise.nom'
            "city": getattr(user_obj, 'city', None),
            "created_at": getattr(user_obj, 'created_at', None),
            "workspace": getattr(cabinet, 'workspace', None),
            "role": getattr(user_obj, 'role', None),
            "address": getattr(user_obj, 'address', None),
            "entreprise_id": entreprise_id,
            "cabinet_id": cabinet_id,
            "must_change_password": getattr(user_obj, 'must_change_password', None),
            "role_local": role_local,  # 🔐 Ajouter le rôle local pour vérification des droits
        }
        return user

    except Exception as e:
        print("❌ Erreur lors de la récupération de l'utilisateur :", e)
        return None
