#!/usr/bin/env python
"""
Vérifier les données dans la table ComptesBancaires pour LAY CONSULTING
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cabinet.settings')
django.setup()

from core.models.models_tables import ComptesBancaires, Entreprises, Bank

print("\n" + "="*80)
print("🔍 VÉRIFICATION TABLE ComptesBancaires vs Bank - LAY CONSULTING")
print("="*80)

# Trouver LAY CONSULTING
try:
    lay = Entreprises.objects.get(nom='LAY CONSULTING')
    print(f"\n✓ Entreprise: {lay.nom} (ID={lay.id})")
except Entreprises.DoesNotExist:
    print("❌ LAY CONSULTING non trouvée")
    exit(1)

# ============ TABLE ComptesBancaires (LEGACY) ============
print(f"\n📊 TABLE ComptesBancaires (legacy):")
comptes_legacy = ComptesBancaires.objects.filter(entreprise_id=lay.id)
print(f"   Nombre de comptes: {comptes_legacy.count()}")

if comptes_legacy.exists():
    for compte in comptes_legacy:
        print(f"\n   • ID: {compte.id}")
        print(f"     Nom Banque: {compte.nom_banque}")
        print(f"     IBAN: {compte.iban}")
        print(f"     Entreprise: {compte.entreprise_id}")
else:
    print("   ❌ AUCUN COMPTE dans ComptesBancaires!")

# ============ TABLE Bank (MODERN) ============
print(f"\n📊 TABLE Bank (modern):")
comptes_bank = Bank.objects.filter(entreprise_id=lay.id)
print(f"   Nombre de comptes: {comptes_bank.count()}")

if comptes_bank.exists():
    for bank in comptes_bank:
        print(f"\n   • ID: {bank.id}")
        print(f"     Nom: {bank.nom}")
        print(f"     IBAN: {bank.iban}")
        print(f"     Devise: {bank.devise}")
        print(f"     Actif: {bank.actif}")
        print(f"     Journal: {bank.journal}")
        print(f"     Compte Plan: {bank.compte_banque}")
        print(f"     Entreprise: {bank.entreprise_id}")
else:
    print("   ❌ AUCUN COMPTE dans Bank!")

print("\n" + "="*80)
print("✅ Vérification terminée")
print("="*80 + "\n")
