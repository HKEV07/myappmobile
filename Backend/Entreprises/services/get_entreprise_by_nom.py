from Entreprises.models import Entreprises

def get_entreprise_by_nom(nom):
    """
    Récupère l'ID d'une entreprise à partir de son nom.
    Retourne None si l'entreprise n'existe pas ou en cas d'erreur.
    """
    try:
        entreprise = Entreprises.objects.filter(nom=nom).first()
        return entreprise.id if entreprise else None
    except Exception as e:
        print("❌ Erreur lors de la vérification de l'entreprise :", e)
        return None
