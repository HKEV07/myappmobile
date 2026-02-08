from django.db.models import F, Sum
from core.models.models_tables import LignesEcritures, EcrituresComptables, Factures, Tiers, JournauxComptables
from .get_type_compte import get_type_compte

def generer_grand_livre(entreprise_id, compte, date_debut, date_fin):
    # 🔐 Get all journals for this enterprise to prevent cross-enterprise leakage
    entreprise_journals = JournauxComptables.objects.filter(
        entreprise_id=entreprise_id
    ).values_list('id_journal', flat=True)

    lignes_qs = (
        LignesEcritures.objects
        .filter(
            id_ecriture__date_ecriture__range=(date_debut, date_fin),
            id_ecriture__journal_id__in=entreprise_journals,  # ✅ Filter by enterprise journals
            compte_comptable=compte
        )
        .annotate(
            date=F('id_ecriture__date_ecriture'),
            libelle=F('libelle_ligne'),
            facture_id=F('id_ecriture__facture_id'),
            mouvement_id=F('id_ecriture__mouvement_id'),
        )
        .order_by('id_ecriture__date_ecriture', 'id_ecriture')
        .values('date', 'libelle', 'debit', 'credit',
                'facture_id', 'mouvement_id', 'tiers_id')
    )

    type_compte = get_type_compte(compte)
    solde_cumule = 0
    resultat = []

    for ligne in lignes_qs:
        debit = ligne['debit'] or 0
        credit = ligne['credit'] or 0

        # 🔹 Manually fetch the Tiers name
        tiers_nom = None
        if ligne['tiers_id']:
            t = Tiers.objects.filter(id=ligne['tiers_id']).first()
            tiers_nom = t.nom if t else None

        # 🔹 Calculate running balance
        if type_compte in ["actif", "charge"]:
            solde_cumule += debit - credit
        else:
            solde_cumule += credit - debit

        resultat.append({
            "date": ligne['date'].strftime("%Y-%m-%d") if ligne['date'] else None,
            "libelle": ligne['libelle'],
            "debit": float(debit),
            "credit": float(credit),
            "solde_cumule": float(solde_cumule),
            "facture_id": ligne['facture_id'],
            "mouvement_id": ligne['mouvement_id'],
            "tiers": tiers_nom
        })

    return resultat
