from django.db import transaction
from core.models.models_tables import Immobilisations, Exercices

def update_immobilisations(data):
    """
    Met à jour une immobilisation existante dans la base de données via ORM Django.
    """
    try:
        # Validation de l'ID
        immobilisation_id = data.get('id')
        if not immobilisation_id:
            print("❌ ID d'immobilisation manquant.")
            return False

        immobilisation = Immobilisations.objects.get(id=immobilisation_id)

        # Mise à jour des champs
        immobilisation.libelle = data.get('libelle', immobilisation.libelle)
        immobilisation.classe = data.get('classe', immobilisation.classe)
        immobilisation.compte_immobilisation = data.get('compte_immobilisation', immobilisation.compte_immobilisation)
        immobilisation.compte_amortissement = data.get('compte_amortissement', immobilisation.compte_amortissement)
        immobilisation.compte_dotation = data.get('compte_dotation', immobilisation.compte_dotation)
        immobilisation.valeur_origine = data.get('valeur_origine', immobilisation.valeur_origine)
        immobilisation.date_mise_en_service = data.get('date_mise_en_service', immobilisation.date_mise_en_service)
        immobilisation.duree = data.get('duree', immobilisation.duree)
        immobilisation.methode = data.get('methode', immobilisation.methode)
        immobilisation.statut = data.get('statut', immobilisation.statut)

        # Si exercice_id fourni → lier à l'objet Exercice correspondant
        exercice_id = data.get('exercice_id')
        if exercice_id:
            try:
                immobilisation.exercice = Exercices.objects.get(id=exercice_id)
            except Exercices.DoesNotExist:
                print(f"⚠️ Exercice {exercice_id} introuvable.")
                immobilisation.exercice = None

        # Commit transaction
        with transaction.atomic():
            immobilisation.save()

        print(f"✅ Immobilisation {immobilisation_id} mise à jour avec succès.")
        return True

    except Immobilisations.DoesNotExist:
        print(f"❌ Immobilisation avec ID {data.get('id')} introuvable.")
        return False

    except Exception as e:
        print(f"❌ Erreur lors de la mise à jour : {e}")
        return False
