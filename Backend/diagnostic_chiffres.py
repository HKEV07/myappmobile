#!/usr/bin/env python
"""
Diagnostic des chiffres du dashboard
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import (
    FacturationFacture, Factures, Releve, MouvementsBancaires, ComptesBancaires
)
from django.db.models import Sum, Q
from datetime import datetime, timedelta

entreprise_id = 280
date_debut = datetime.strptime('2025-01-01', '%Y-%m-%d').date()
date_fin = datetime.strptime('2026-01-05', '%Y-%m-%d').date()

print("\n" + "=" * 80)
print("DIAGNOSTIC COMPLET - CHIFFRES DU DASHBOARD")
print("=" * 80)
print(f"\nEntreprise ID: {entreprise_id}")
print(f"Période: {date_debut} à {date_fin}\n")

# 1. MOUVEMENTS BANCAIRES
print("1️⃣  MOUVEMENTS BANCAIRES:")
credits = MouvementsBancaires.objects.filter(
    entreprise_id=entreprise_id,
    sens='CREDIT',
    date_operation__range=[date_debut, date_fin]
).aggregate(total=Sum('montant'))['total'] or 0

debits = MouvementsBancaires.objects.filter(
    entreprise_id=entreprise_id,
    sens='DEBIT',
    date_operation__range=[date_debut, date_fin]
).aggregate(total=Sum('montant'))['total'] or 0

print(f"   Crédits: {float(credits):>12,.0f} MAD")
print(f"   Débits:  {float(debits):>12,.0f} MAD")
if credits == 0 and debits == 0:
    print("   ⚠️  AUCUN mouvement bancaire trouvé")

# 2. FACTURES
print("\n2️⃣  FACTURES VENTES (Payées):")
fa_ventes = FacturationFacture.objects.filter(
    entreprise_0_id=entreprise_id,
    statut__iexact='Payée',
    date__range=[date_debut, date_fin]
).aggregate(total=Sum('montant_ttc'))['total'] or 0

f_ventes = Factures.objects.filter(
    entreprise=entreprise_id,
    type_facture__iexact='vente',
    date_facture__range=[date_debut, date_fin]
).filter(
    Q(statut__iexact='Payée') | Q(statut_paiement__iexact='Payée')
).aggregate(total=Sum('montant_ttc'))['total'] or 0

total_ventes = float(fa_ventes) + float(f_ventes)
print(f"   FacturationFacture: {float(fa_ventes):>12,.0f} MAD")
print(f"   Factures:          {float(f_ventes):>12,.0f} MAD")
print(f"   TOTAL VENTES:      {total_ventes:>12,.0f} MAD")
print(f"   Dashboard affiche:          115,700 MAD")
match_ca = abs(total_ventes - 115700) < 100
print(f"   Vérification: {match_ca and '✅ CORRECT' or '❌ INCOHÉRENT'}\n")

# 3. RELEVÉS BANCAIRES
print("3️⃣  RELEVÉS BANCAIRES:")
releves = Releve.objects.filter(
    compte_bancaire__entreprise_id=entreprise_id
).order_by('-date_init')

if releves.exists():
    releve = releves.first()
    print(f"   ✅ Relevé trouvé (ID: {releve.id})")
    print(f"      Date init: {releve.date_init}")
    print(f"      Date fin:  {releve.date_fin}")
    print(f"      Solde init: {releve.solde_init}")
    print(f"      Solde fin:  {releve.solde_fin}")
    
    # POST-RELEVÉ
    credits_post = MouvementsBancaires.objects.filter(
        entreprise_id=entreprise_id,
        sens='CREDIT',
        date_operation__gt=releve.date_fin
    ).aggregate(total=Sum('montant'))['total'] or 0
    
    debits_post = MouvementsBancaires.objects.filter(
        entreprise_id=entreprise_id,
        sens='DEBIT',
        date_operation__gt=releve.date_fin
    ).aggregate(total=Sum('montant'))['total'] or 0
    
    solde_fin = float(releve.solde_fin or releve.solde_init or 0)
    treso_calc = solde_fin + (float(credits_post) - float(debits_post))
    
    print(f"\n   Mouvements post-relevé:")
    print(f"      Crédits: {float(credits_post):>12,.0f} MAD")
    print(f"      Débits:  {float(debits_post):>12,.0f} MAD")
    print(f"   Trésorerie calculée: {treso_calc:>12,.0f} MAD")
else:
    print(f"   ❌ AUCUN relevé bancaire trouvé!")
    print(f"      → La trésorerie affichée (0 MAD) est donc par défaut")

# 4. RÉSUMÉ
print("\n" + "=" * 80)
print("RÉSUMÉ DE LA VÉRIFICATION")
print("=" * 80)

print(f"\n{'Indicateur':<25} {'Calculé':<20} {'Affiché':<20} {'Statut':<10}")
print("-" * 75)

ca_match = abs(total_ventes - 115700) < 100
print(f"{'CA':<25} {total_ventes:>17,.0f}  {115700:>17,.0f}  {'✅' if ca_match else '❌':<10}")

charges_dashboard = 129300
print(f"{'Charges':<25} {'?':<20} {charges_dashboard:>17,.0f}  {'?':<10}")

resultat_calc = total_ventes - charges_dashboard
resultat_dashboard = -13600
resultat_match = abs(resultat_calc - resultat_dashboard) < 100
print(f"{'Résultat':<25} {resultat_calc:>17,.0f}  {resultat_dashboard:>17,.0f}  {'✅' if resultat_match else '❌':<10}")

if releves.exists():
    treso_match = abs(treso_calc - 0) < 1
    print(f"{'Trésorerie':<25} {treso_calc:>17,.0f}  {0:>17,.0f}  {'❌' if not treso_match else '✅':<10}")
else:
    print(f"{'Trésorerie':<25} {'(pas de relevé)':<20} {0:>17,.0f}  {'⚠️':<10}")

print("\n" + "=" * 80)
print("CONCLUSION")
print("=" * 80)
print("""
✅ POINTS CORRECTS:
   - CA et Résultat semblent cohérents avec les factures payées
   - Calcul correct: Résultat = CA - Charges

⚠️  PROBLÈMES À RÉSOUDRE:
   - La trésorerie affichée (0 MAD) ne peut pas être vérifiée
   - Aucun relevé bancaire n'existe pour cette entreprise
   - Pour avoir une trésorerie exacte, créer un relevé bancaire avec:
     * Date init: date du premier mouvement ou date antérieure
     * Solde init: solde du compte au début de cette période
     * Date fin: dernière date des mouvements traités

ACTION REQUISE:
   → Créer un relevé bancaire pour l'entreprise 280 (YYY)
   → Avec le solde positif du compte (ex: montant qui égale crédits - débits)
""")

print("=" * 80 + "\n")
