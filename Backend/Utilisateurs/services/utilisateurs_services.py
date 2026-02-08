# users/services.py
from django.db.models import Prefetch
from Entreprises.models import  Entreprises
from Utilisateurs.models import Users ,UtilisateursEntreprises


def get_user_by_email(email):
    """
    Récupère un utilisateur et ses informations d'entreprise par email en utilisant l'ORM Django.
    """
    try:
        # Récupérer l'utilisateur
        user = Users.objects.filter(email=email).first()
        if not user:
            return None

        # Récupérer la première relation entreprise de l'utilisateur (triée par id)
        ue = UtilisateursEntreprises.objects.filter(user_id=user.id).order_by('id').first()
        entreprise = None
        entreprise_id = None
        denomination = None
        if ue:
            entreprise_id = ue.entreprise_id
            entreprise_obj = Entreprises.objects.filter(id=ue.entreprise_id).first()
            if entreprise_obj:
                denomination = entreprise_obj.nom

        user_data = {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone": user.phone,
            "hashed_password": user.password,
            "denomination": denomination,
            "city": user.city,
            "created_at": user.created_at,
            "workspace": user.workspace,
            "role": user.role,
            "address": user.address,
            "entreprise_id": entreprise_id,
            "must_change_password": user.must_change_password,
        }

        return user_data

    except Exception as e:
        print(f"❌ Erreur lors de la récupération de l'utilisateur : {e}")
        return None
