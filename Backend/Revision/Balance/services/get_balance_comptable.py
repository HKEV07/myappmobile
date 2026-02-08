from django.db.models import Sum, F, DecimalField
from core.models.models_tables import LignesEcritures, EcrituresComptables, Factures, PlanComptable, JournauxComptables

def get_balance_comptable(id_en, date_debut, date_fin):
    """
    🔐 Récupère la balance comptable entre deux dates pour une entreprise donnée.
    Filtre par journal.entreprise_id pour éviter les fuites de données cross-enterprise.
    """
    # Get all journals for this enterprise
    entreprise_journals = JournauxComptables.objects.filter(
        entreprise_id=id_en
    ).values_list('id_journal', flat=True)
    
    lignes = (
        LignesEcritures.objects
        .filter(
            id_ecriture__date_ecriture__range=(date_debut, date_fin),
            id_ecriture__journal_id__in=entreprise_journals  # ✅ Filter by enterprise journals
        )
        .values('compte_comptable')
        .annotate(
            debit_total=Sum('debit', output_field=DecimalField()),
            credit_total=Sum('credit', output_field=DecimalField()),
            solde_final=Sum(F('debit') - F('credit'), output_field=DecimalField())
        )
        .order_by('compte_comptable')
    )

    result = []
    for l in lignes:
        compte = l['compte_comptable'] or 0
        result.append({
            'Compte': str(compte),
            'Libellé': f"Compte {compte}",
            'Classe': str(compte)[0] if compte else None,
            'Débit total': float(l['debit_total'] or 0),
            'Crédit total': float(l['credit_total'] or 0),
            'Solde final': float(l['solde_final'] or 0),
        })

    return result