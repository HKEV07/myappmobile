# app/dashboard/services.py
from datetime import datetime, timedelta
from django.db.models import Sum, F, Case, When, FloatField
from Banque.services.get_sold_init import get_last_solde_initial
from core.models.models_tables import MouvementsBancaires


def get_repartition_charges_evolution(period='historic', entreprise_id=None):
    """
    Récupère l'évolution temporelle des mouvements bancaires séparés en débits et crédits
    à partir des modèles Django MouvementBancaire et CompteBancaire.

    Args:
        period (str): '7days', '30days' ou 'historic'
        entreprise_id (int): identifiant de l'entreprise à filtrer
    
    Returns:
        list: [{"mois": "Jan", "debits": 5000, "credits": 8000, "solde": 12000}, ...]
    """
    try:
        # 🔹 Filtrer par entreprise
        mouvements = MouvementsBancaires.objects.select_related('compte_bancaire')
        if entreprise_id:
            mouvements = mouvements.filter(compte_bancaire__entreprise_id=entreprise_id)
        
        # Récupérer le solde initial
        sold_init = get_last_solde_initial(entreprise_id)
        solde_cumule = float(sold_init) if sold_init else 0.0
        
        # 🔹 Filtrer par période
        if period in ['7days', '30days']:
            jours = 7 if period == '7days' else 30
            date_debut = datetime.now() - timedelta(days=jours)
            
            # Calculer le solde avant la période (mouvements avant date_debut)
            mouvements_avant = MouvementsBancaires.objects.select_related('compte_bancaire')
            if entreprise_id:
                mouvements_avant = mouvements_avant.filter(compte_bancaire__entreprise_id=entreprise_id)
            mouvements_avant = mouvements_avant.filter(date_operation__date__lt=date_debut.date())
            
            solde_avant = mouvements_avant.aggregate(
                total_credits=Sum(Case(When(sens='CREDIT', then=F('montant')), default=0, output_field=FloatField())),
                total_debits=Sum(Case(When(sens='DEBIT', then=F('montant')), default=0, output_field=FloatField()))
            )
            solde_cumule += (solde_avant['total_credits'] or 0) - (solde_avant['total_debits'] or 0)
            
            # Filtrer les mouvements de la période
            mouvements = mouvements.filter(date_operation__date__gte=date_debut.date())

            # Grouper par jour
            mouvements_grouped = mouvements.annotate(
                date_jour=F('date_operation__date')
            ).values('date_jour').annotate(
                debits=Sum(Case(When(sens='DEBIT', then=F('montant')), default=0, output_field=FloatField())),
                credits=Sum(Case(When(sens='CREDIT', then=F('montant')), default=0, output_field=FloatField()))
            ).order_by('date_jour')

            result = []
            for row in mouvements_grouped:
                credits = row['credits'] or 0
                debits = row['debits'] or 0
                solde_cumule += credits - debits
                result.append({
                    "mois": row['date_jour'].strftime('%d %b'),
                    "debits": debits,
                    "credits": credits,
                    "solde": round(solde_cumule, 2)
                })

        else:  # 'historic'
            # Grouper par mois et année
            mouvements_grouped = mouvements.annotate(
                mois_num=F('date_operation__month'),
                annee=F('date_operation__year')
            ).values('mois_num', 'annee').annotate(
                debits=Sum(Case(When(sens='DEBIT', then=F('montant')), default=0, output_field=FloatField())),
                credits=Sum(Case(When(sens='CREDIT', then=F('montant')), default=0, output_field=FloatField()))
            ).order_by('annee', 'mois_num')

            mois_mapping = {
                1: 'Jan', 2: 'Fév', 3: 'Mar', 4: 'Avr', 5: 'Mai', 6: 'Jun',
                7: 'Jul', 8: 'Aoû', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Déc'
            }

            result = []
            for row in mouvements_grouped:
                credits = row['credits'] or 0
                debits = row['debits'] or 0
                solde_cumule += credits - debits
                result.append({
                    "mois": f"{mois_mapping.get(row['mois_num'], str(row['mois_num']))} {row['annee']}",
                    "debits": debits,
                    "credits": credits,
                    "solde": round(solde_cumule, 2)
                })

        return result

    except Exception as e:
        print("❌ Erreur ORM évolution:", e)
        import traceback
        traceback.print_exc()
        return []
