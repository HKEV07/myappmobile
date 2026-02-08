#!/usr/bin/env python3
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Banque.models import MouvementsBancaires
from django.db.models import Sum

# Filtrer les mouvements pour Banque Populaire (compte 293) en 2025
mouvements = MouvementsBancaires.objects.filter(
    compte_bancaire_id=293,
    date__year=2025
)

print(f"✅ Nombre de mouvements: {mouvements.count()}")

# Calculer la somme simple (comme dans le frontend)
total = mouvements.aggregate(Sum('montant'))['montant__sum'] or 0
print(f"📊 Somme simple des montants: {total:.2f}")

# Afficher les 5 premiers mouvements
print("\n📋 Premiers mouvements:")
for m in mouvements[:5]:
    print(f"  - {m.date} | {m.libelle[:40]:40} | {m.montant:>12} ({m.sens})")

# Vérifier si tous les mouvements sont signés correctement
debits = mouvements.filter(sens='DEBIT').aggregate(Sum('montant'))['montant__sum'] or 0
credits = mouvements.filter(sens='CREDIT').aggregate(Sum('montant'))['montant__sum'] or 0

print(f"\n💰 Total débits: {debits:.2f}")
print(f"💰 Total crédits: {credits:.2f}")
print(f"📐 Différence (crédit - débit): {credits - debits:.2f}")

# Vérifier le solde final du compte
from Banque.models import CompteBancaire
compte = CompteBancaire.objects.get(id=293)
print(f"\n🏦 Solde du compte: {compte.solde_fin:.2f}")
print(f"📊 Écart avec variation: {compte.solde_fin - total:.2f}")
