from core.models.models_tables import (
    Exercices, EcrituresComptables, JournauxComptables, LignesEcritures
)
from django.db import transaction



def add_ecriture_lignes_service(data):
    rows = data.get('rows', [])
    entreprise_id = data.get('entreprise_id')

    if not rows:
        return {"error": "Aucune ligne reçue"}, 400
    if not entreprise_id:
        return {"error": "entreprise_id manquant"}, 400

    ecriture_ids = []

    try:
        with transaction.atomic():
            for row in rows:
                date_ecriture = row.get('date')
                libelle = row.get('libellePiece')
                reference = row.get('piece')
                lignes = row.get('lignes', [])

                # Correction : utiliser le journal_id du front si présent, sinon fallback mapping
                journal_id = row.get('journal_id')

                # 🔍 Exercice actif pour cette date
                exercice = Exercices.objects.filter(
                    entreprise_id=entreprise_id,
                    date_debut__lte=date_ecriture,
                    date_fin__gte=date_ecriture
                ).first()

                if not exercice:
                    return {'error': f'Aucun exercice trouvé pour la date {date_ecriture}'}, 404

                # 📥 Création de l'écriture
                ecriture = EcrituresComptables.objects.create(
                    exercice=exercice,
                    journal_id=journal_id,
                    date_ecriture=date_ecriture,
                    libelle=libelle,
                    status='en attente',
                    reference=reference
                )
                ecriture_ids.append(ecriture.id)

                # 📥 Création des lignes
                for ligne in lignes:
                    LignesEcritures.objects.create(
                        id_ecriture=ecriture,
                        compte_comptable=ligne.get('compte'),
                        libelle_ligne=ligne.get('categorie') or ligne.get('libelle'),
                        debit=ligne.get('debit', 0),
                        credit=ligne.get('credit', 0),
                        tiers_id=ligne.get('tiers_id')
                    )

        return {'success': True, 'ecriture_ids': ecriture_ids}, 201

    except Exception as e:
        return {'error': 'Erreur serveur', 'details': str(e)}, 500
