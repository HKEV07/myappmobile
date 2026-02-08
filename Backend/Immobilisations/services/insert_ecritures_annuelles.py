from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from django.db import transaction
from core.models.models_tables import Immobilisations, AmortissementsPrevisionnels, EcrituresComptables, LignesEcritures

def insert_ecritures_annuelles(immobilisation_id):
    """
    Génère une écriture par année pour une immobilisation donnée
    à partir du plan d’amortissement, en utilisant Django ORM.
    """

    # 1️⃣ Récupérer l’immobilisation
    try:
        immo = Immobilisations.objects.get(id=immobilisation_id)
    except Immobilisations.DoesNotExist:
        raise ValueError("Immobilisation introuvable")

    # 2️⃣ Récupérer les amortissements
    amortissements = AmortissementsPrevisionnels.objects.filter(
        immobilisation_id=immobilisation_id
    ).order_by("date_echeance")

    if not amortissements.exists():
        raise ValueError("Aucun plan d’amortissement trouvé")

    # 3️⃣ Grouper par année
    amort_by_year = defaultdict(Decimal)
    for a in amortissements:
        amort_by_year[a.date_echeance.year] += a.montant

    results = []
    journal_id = 4

    # 4️⃣ Transaction pour insertion sécurisée
    with transaction.atomic():
        for year, total_montant in amort_by_year.items():
            date_ecriture = datetime(year, 12, 31)
            reference = f"{journal_id}-IM{immobilisation_id}-{date_ecriture.strftime('%m/%y')}"

            # Vérifier existence
            if EcrituresComptables.objects.filter(
                exercice_id=immo.exercice_id,
                facture_id=immo.facture_id,
                date_ecriture=date_ecriture
            ).exists():
                continue

            # Créer écriture comptable
            ecriture = EcrituresComptables.objects.create(
                exercice_id=immo.exercice_id,
                journal_id=journal_id,
                date_ecriture=date_ecriture,
                libelle=f"Amortissement {immo.libelle} - Exercice {year}",
                status="Prévu",
                facture_id=immo.facture_id,
                reference=reference
            )

            # Lignes débit/crédit
            LignesEcritures.objects.bulk_create([
                LignesEcritures(
                    id_ecriture=ecriture.id,
                    compte_comptable=immo.compte_dotation,
                    libelle_ligne=f"Dotation immo IM{immobilisation_id} ({year})",
                    debit=total_montant,
                    credit=0
                ),
                LignesEcritures(
                    id_ecriture=ecriture.id,
                    compte_comptable=immo.compte_amortissement,
                    libelle_ligne=f"Amortissement cumulé IM{immobilisation_id} ({year})",
                    debit=0,
                    credit=total_montant
                )
            ])

            results.append({
                "annee": year,
                "ecriture_id": ecriture.id,
                "reference": reference,
                "montant_total": total_montant
            })

    return results
