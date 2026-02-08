from django.db.models import Q, Subquery
from core.models.models_tables import (
    EcrituresComptables, LignesEcritures,
    JournauxComptables, Factures
)
from Revision.Journaux.models import JournalComptesDefaut

def get_ecritures_service(entreprise_id, date_debut, date_fin, journal_id):

    if not date_debut or not date_fin:
        return {"error": "Les paramètres date_debut et date_fin sont requis"}, 400

    # 🔐 CRITICAL: Filter by entreprise_id to prevent cross-enterprise data leakage
    # Get journals for this enterprise first
    entreprise_journals = JournauxComptables.objects.filter(
        entreprise_id=entreprise_id
    ).values_list('id_journal', flat=True)
    
    # Récupérer les écritures UNIQUEMENT pour les journaux de cette entreprise
    queryset = (
        EcrituresComptables.objects
        .filter(
            date_ecriture__range=[date_debut, date_fin],
            journal_id__in=entreprise_journals  # ✅ Only journals of this enterprise
        )
        .select_related("journal")
        .prefetch_related("lignesecritures_set")
        .order_by("date_ecriture", "id")  # Ordre chronologique (plus ancien au plus récent)
    )

    # Filtrer par journal si fourni
    if journal_id and journal_id != "all":
        queryset = queryset.filter(journal_id=journal_id)

    result = []
    numero_ecriture = 0  # Compteur pour les numéros chronologiques
    last_ecriture_id = None  # Pour détecter quand on change d'écriture

    for ecriture in queryset:
        # Incrémenter le numéro seulement si c'est une nouvelle écriture
        if ecriture.id != last_ecriture_id:
            numero_ecriture += 1
            last_ecriture_id = ecriture.id
        
        for ligne in ecriture.lignesecritures_set.all():
            result.append({
                "id": ligne.id,  # ✅ ID de LignesEcritures, pas EcrituresComptables!
                "ecriture_id": ecriture.id,  # Garder aussi l'ID parent si besoin
                "numero_ecriture": numero_ecriture,  # Même numéro pour toutes les lignes de cette écriture
                "exercice_id": ecriture.exercice_id,
                "journal_id": ecriture.journal_id,
                "date_ecriture": ecriture.date_ecriture.strftime("%Y-%m-%d"),
                "libelle": ecriture.libelle,
                "status": ecriture.status,
                "facture_id": ecriture.facture_id,
                "mouvement_id": ecriture.mouvement_id,
                "reference": ecriture.reference,
                "journal_code": ecriture.journal.code if ecriture.journal else None,
                "journal_libelle": ecriture.journal.libelle if ecriture.journal else None,
                "journal_type": ecriture.journal.type_journal if ecriture.journal else None,
                "compte_comptable": ligne.compte_comptable,
                "debit": ligne.debit,
                "credit": ligne.credit,
            })

    return result, 200
