from Entreprises.models import Entreprises

def insert_entreprise(entreprise_data):
    """
    Insère une nouvelle entreprise dans la base de données
    et renvoie son ID. Vérifie l'unicité du nom d'entreprise.
    """
    try:
        nom_entreprise = entreprise_data.get("denomination", "").strip()
        
        # Vérification de l'unicité du nom (insensible à la casse)
        if Entreprises.objects.filter(nom__iexact=nom_entreprise).exists():
            print(f"❌ Une entreprise avec le nom '{nom_entreprise}' existe déjà")
            return None
        
        entreprise = Entreprises.objects.create(
            nom=nom_entreprise,
            adresse=entreprise_data.get("address"),
            workspace=entreprise_data.get("workspace"),
            telephone=entreprise_data.get("phone"),
            email=entreprise_data.get("email")
        )
        print(f"✅ Entreprise insérée : {entreprise.nom} - Email: {entreprise.email}")
        return entreprise.id
    except Exception as e:
        print("❌ Erreur lors de l'insertion de l'entreprise :", e)
        return None
