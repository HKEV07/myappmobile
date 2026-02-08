from Entreprises.models import Entreprises  # adapte ton chemin


def get_entreprise_complete(entreprise_id):
    """
    Récupère les informations complètes d'une entreprise via l'ORM Django.
    Retourne un dict avec les clés attendues :
    nom, adresse, telephone, email, rib, ice, rc, tp, code_swift, id_fiscale, workspace.
    Retourne {} si l'entreprise n'existe pas ou en cas d'erreur.
    """
    try:
        if not entreprise_id:
            return {}

        # Récupérer l'entreprise via l'ORM
        entreprise = Entreprises.objects.filter(id=entreprise_id).first()
        if not entreprise:
            return {}

        # Retourner sous forme de dictionnaire
        entreprise_data = {
            "nom": entreprise.nom or "",
            "adresse": entreprise.adresse or "",
            "telephone": entreprise.telephone or "",
            "email": entreprise.email or "",
            "rib": entreprise.rib or "",
            "ice": entreprise.ice or "",
            "rc": entreprise.rc or "",
            "tp": entreprise.tp or "",
            "code_swift": entreprise.code_swift or "",
            "id_fiscale": entreprise.id_fiscale or "",
            "workspace": entreprise.workspace or ""
        }
        return entreprise_data

    except Exception as e:
        print(f"⚠️ Erreur get_entreprise_complete: {e}")
        return {}
