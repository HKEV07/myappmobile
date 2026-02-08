from django.db import transaction
from core.models.models_tables import EcrituresComptables, LignesEcritures, Exercices
from Revision.Journaux.models import JournauxComptables

def add_ecriture_service(
    entreprise_id,
    journal_id,
    date_ecriture,
    libelle,
    compte,
    debit,
    credit,
    piece=None,
    status="Prévu",
    exercice_id=None,
    libelle_ligne=None,
    tiers_id=None,
):
    """
    Crée une écriture comptable avec une ligne.
    """
    if not journal_id or not date_ecriture or not libelle:
        return {"error": "Les champs journal_id, date_ecriture et libelle sont requis"}, 400

    # Vérifier que le journal existe
    try:
        journal = JournauxComptables.objects.get(id_journal=journal_id)
    except JournauxComptables.DoesNotExist:
        return {"error": "Journal non trouvé pour cette entreprise"}, 403

    # Récupérer l'exercice actif si non fourni
    if not exercice_id:
        exercice = (
            Exercices.objects.filter()
            .order_by("-date_debut")
            .first()
        )
        if exercice:
            exercice_id = exercice.id
        else:
            return {"error": "Aucun exercice trouvé"}, 400

    try:
        with transaction.atomic():
            # Créer l'écriture comptable
            ecriture = EcrituresComptables.objects.create(
                exercice_id=exercice_id,
                journal=journal,
                date_ecriture=date_ecriture,
                libelle=libelle,
                status=status,
                reference=piece,
                # entreprise_id field does not exist on model; add if needed
            )

            # Créer la ligne associée
            LignesEcritures.objects.create(
                id_ecriture=ecriture,
                compte_comptable=compte,
                libelle_ligne=libelle_ligne or libelle,
                debit=debit or 0,
                credit=credit or 0,
                tiers_id=tiers_id
            )

        return {
            "message": "Écriture et ligne ajoutées avec succès",
            "id_ecriture": ecriture.id,
            "journal_id": journal_id,
            "date_ecriture": date_ecriture,
        }, 201

    except Exception as e:
        return {"error": str(e)}, 500
