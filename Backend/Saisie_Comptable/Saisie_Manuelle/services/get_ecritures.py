from core.models.models_tables import Exercices, EcrituresComptables
from django.core.exceptions import ObjectDoesNotExist

def get_ecritures_by_entreprise(entreprise_id):
    if not entreprise_id:
        return {'error': 'entreprise_id manquant'}, 400

    try:
        # 1. Récupérer le dernier exercice actif de l'entreprise
        exercice = Exercices.objects.filter(entreprise_id=entreprise_id).order_by('-date_debut').first()
        if not exercice:
            return {'error': 'Aucun exercice trouvé pour cette entreprise'}, 404

        # 2. Récupérer les écritures liées à cet exercice
        ecritures_qs = EcrituresComptables.objects.filter(exercice=exercice).order_by('-date_ecriture')

        data = []
        for e in ecritures_qs:
            data.append({
                'id': e.id,
                'exercice_id': e.exercice.id if e.exercice else None,
                'journal_id': e.journal.id_journal if e.journal else None,
                'date_ecriture': e.date_ecriture,
                'libelle': e.libelle,
                'status': e.status,
                'facture_id': e.facture_id,
                'mouvement_id': e.mouvement.id if e.mouvement else None,
                'reference': e.reference
            })

        return {'data': data}, 200

    except Exception as e:
        print("Erreur lors de la récupération des écritures :", e)
        return {'error': 'Erreur serveur'}, 500
