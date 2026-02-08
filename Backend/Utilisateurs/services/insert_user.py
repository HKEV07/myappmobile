from Utilisateurs.models import Users
from django.contrib.auth.hashers import make_password

def insert_user(user_data, entreprise_id):
    """
    Insère un utilisateur via ORM.
    Retourne l'ID de l'utilisateur ou None si déjà existant.
    """
    try:
        # Vérifier si l'utilisateur existe déjà par email
        existing_user = Users.objects.filter(email=user_data["email"]).first()
        if existing_user:
            print("ℹ️ Utilisateur déjà existant :", user_data["email"])
            return None

        # Création de l'utilisateur
        user = Users(
            first_name=user_data["firstName"],
            last_name=user_data["lastName"],
            email=user_data["email"],
            phone=user_data.get("phone"),
            city=user_data.get("city"),
            role='user',
            address=user_data.get("address"),
            entreprise_id=entreprise_id,
            company_name=user_data.get("denomination"),
            workspace=user_data.get("workspace"),
            cabinet_id=user_data.get("cabinet_id") if user_data.get("cabinet_id") else None,
        )
        user.password = make_password(user_data["password"])
        user.save()

        print(f"✅ Utilisateur inséré : {user.email} - Entreprise: {user.company_name}")
        return user.id

    except Exception as e:
        print("❌ Erreur lors de l'insertion de l'utilisateur :", e)
        return None