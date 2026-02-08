from datetime import timedelta, datetime
from Entreprises.models import Entreprises
from core.models.models_tables import Exercices

def create_exercice_for_entreprise(entreprise_id):
    """
    Crée automatiquement un exercice pour une entreprise donnée,
    en récupérant la date_creation depuis la table Entreprises.
    Si pas de date_creation, utilise l'année actuelle comme défaut.
    """
    try:
        entreprise = Entreprises.objects.get(id=entreprise_id)

        # Déterminer la date de début de l'exercice
        if entreprise.date_creation:
            date_debut = entreprise.date_creation.date()
        else:
            # Si pas de date_creation, utiliser le 1er janvier de l'année actuelle
            print(f"⚠️ Aucune date_creation pour l'entreprise ID {entreprise_id}. Utilisation de l'année actuelle.")
            date_debut = datetime.now().date().replace(month=1, day=1)
        
        date_fin = date_debut.replace(year=date_debut.year + 1) - timedelta(days=1)
        annee = date_debut.year
        libelle = f"Exercice {annee}"
        statut = "ouvert"

        # Vérifier si un exercice existe déjà pour cette année
        if Exercices.objects.filter(entreprise_id=entreprise_id, annee=annee).exists():
            print(f"↪️ Exercice {annee} existe déjà pour entreprise ID {entreprise_id}.")
            return False

        # Création du nouvel exercice
        Exercices.objects.create(
            annee=annee,
            date_debut=date_debut,
            date_fin=date_fin,
            statut=statut,
            entreprise_id=entreprise_id,
            libelle=libelle
        )

        print(f"✅ Exercice {annee} créé pour l'entreprise ID {entreprise_id}.")
        return True

    except Entreprises.DoesNotExist:
        print(f"❌ Entreprise avec ID {entreprise_id} introuvable")
        return False
    except Exception as e:
        print(f"❌ Erreur lors de la création de l'exercice : {e}")
        return False
