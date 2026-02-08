#!/usr/bin/env python
"""
Vérifier les comptes bancaires dans la table Bank pour LAY CONSULTING
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Entreprises.models.Entreprises import Entreprises
from core.models.models_tables import Bank

print("=" * 70)
print("🔍 VÉRIFICATION TABLE BANK - LAY CONSULTING")
print("=" * 70)

# Trouver LAY CONSULTING
try:
    ent = Entreprises.objects.get(nom__icontains='LAY CONSULTING')
    print(f"\n✓ Entreprise: {ent.nom} (ID={ent.id})")
except Entreprises.DoesNotExist:
    print("\n❌ Entreprise LAY CONSULTING non trouvée")
    sys.exit(1)

# Vérifier les comptes dans la table Bank
banques = Bank.objects.filter(entreprise_id=ent.id)
print(f"\n📊 Comptes bancaires dans la table Bank: {banques.count()}\n")

if banques.count() == 0:
    print("⚠️ Aucun compte bancaire trouvé dans la table Bank")
    print("\nℹ️ Les comptes bancaires sont créés automatiquement lors de l'import")
    print("   d'un relevé bancaire (OCR).")
else:
    for bank in banques:
        print(f"   • ID: {bank.id}")
        print(f"     Nom: {bank.nom}")
        print(f"     IBAN: {bank.iban}")
        print(f"     Devise: {bank.devise}")
        print(f"     Actif: {bank.actif}")
        if bank.journal:
            print(f"     Journal: {bank.journal.code}")
        if bank.compte_banque:
            print(f"     Compte (PlanComptable): {bank.compte_banque.compte_principal}")
        print()

print("=" * 70)
