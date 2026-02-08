#!/usr/bin/env python3
"""
Script de diagnostic pour identifier les transactions manquantes dans l'extraction OCR.
Compare les transactions du PDF réel vs ce qu'OpenAI a extrait.
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from decimal import Decimal
from collections import defaultdict

# Transactions réelles du PDF (comptées manuellement)
PDF_TRANSACTIONS = [
    # Solde initial: 284361.20, Solde final: 288958.40
    # Format: (date, montant_brut, description_clé)
    ("18/04/2025", -59.00, "PAIEMENT FACT TAXES"),
    ("11/04/2025", -406.55, "COTISATIONS CNSS"),
    ("11/04/2025", -11.00, "COMMISSION"),
    ("08/04/2025", -304.00, "PAIEMENT FACT TAXES"),
    ("08/04/2025", -500.00, "PAIEMENT FACT TAXES"),
    ("07/04/2025", -10.00, "COMMISSION"),
    ("07/04/2025", -6075.00, "VIR. DIGITAL ORDINAIRE"),
    ("07/04/2025", -1.00, "TAXE SUR VALEUR AJOUTEE"),
    ("02/04/2025", -4000.00, "VIR. INSTANTANE"),
    ("02/04/2025", -5000.00, "VIR. INSTANTANE"),
    ("02/04/2025", -25.00, "COMMISSION"),
    ("02/04/2025", -6000.00, "VIR. INSTANTANE"),
    ("02/04/2025", -5000.00, "VIR. INSTANTANE"),
    ("02/04/2025", -2.50, "TAXE SUR VALEUR AJOUTEE"),
    ("02/04/2025", -2.50, "TAXE SUR VALEUR AJOUTEE"),
    ("02/04/2025", -25.00, "COMMISSION"),
    ("02/04/2025", -25.00, "COMMISSION"),
    ("02/04/2025", -2.50, "TAXE SUR VALEUR AJOUTEE"),
    ("02/04/2025", -27.50, "RECUPERATION FRAIS"),
    ("02/04/2025", -2.50, "TAXE SUR VALEUR AJOUTEE"),
    ("02/04/2025", -25.00, "COMMISSION"),
    ("31/03/2025", -15.00, "COMMISSION"),
    ("31/03/2025", -1.50, "TAXE SUR VALEUR AJOUTEE"),
    ("27/03/2025", -5.00, "COMMISSION"),
    ("27/03/2025", -0.50, "TAXE SUR VALEUR AJOUTEE"),
    ("27/03/2025", -9000.00, "VIR. INSTANTANE"),
    ("13/03/2025", -500.00, "PAIEMENT FACT TAXES"),
    ("13/03/2025", -59.00, "PAIEMENT FACT TAXES"),
    ("11/03/2025", -11.00, "COMMISSION"),
    ("11/03/2025", -406.55, "COTISATIONS CNSS"),
    ("03/03/2025", -10.00, "COMMISSION"),
    ("03/03/2025", -1440.00, "VIR. DIGITAL ORDINAIRE"),
    ("03/03/2025", -1.00, "TAXE SUR VALEUR AJOUTEE"),
    ("03/03/2025", -10.00, "COMMISSION"),
    ("03/03/2025", -379.30, "ACHAT PAR CARTE"),
    ("03/03/2025", -6075.00, "VIR. DIGITAL ORDINAIRE"),
    ("03/03/2025", -1.00, "TAXE SUR VALEUR AJOUTEE"),
    ("28/02/2025", -1.50, "TAXE SUR VALEUR AJOUTEE"),
    ("28/02/2025", -15.00, "COMMISSION"),
    ("27/02/2025", -658.17, "PAIEMENT FACT TAXES"),
    ("27/02/2025", -401.00, "ACHAT PAR CARTE"),
    ("27/02/2025", -500.00, "PAIEMENT FACT TAXES"),
    ("26/02/2025", -5000.00, "VIR. DIGITAL ORDINAIRE"),
    ("26/02/2025", -9000.00, "VIR. INSTANTANE"),
    ("26/02/2025", -4000.00, "VIR. DIGITAL ORDINAIRE"),
    ("26/02/2025", -6000.00, "VIR. DIGITAL ORDINAIRE"),
    ("26/02/2025", -5000.00, "VIR. DIGITAL ORDINAIRE"),
    ("26/02/2025", -1.00, "TAXE SUR VALEUR AJOUTEE"),
    ("26/02/2025", -1.00, "TAXE SUR VALEUR AJOUTEE"),
    ("26/02/2025", -1.00, "TAXE SUR VALEUR AJOUTEE"),
    ("26/02/2025", -1.00, "TAXE SUR VALEUR AJOUTEE"),
    ("26/02/2025", -5.00, "COMMISSION"),
    ("26/02/2025", -0.50, "TAXE SUR VALEUR AJOUTEE"),
    ("26/02/2025", -10.00, "COMMISSION"),
    ("26/02/2025", -10.00, "COMMISSION"),
    ("26/02/2025", -10.00, "COMMISSION"),
    ("26/02/2025", -10.00, "COMMISSION"),
    ("19/02/2025", 60869.69, "VIREMENT COMMERCIAL RECU"),
    ("19/02/2025", 54784.70, "VIREMENT COMMERCIAL RECU"),
    ("19/02/2025", -387.00, "ACHAT PAR CARTE"),
    ("12/02/2025", -11.00, "COMMISSION"),
    ("12/02/2025", -406.55, "COTISATIONS CNSS"),
    ("05/02/2025", -1.00, "TAXE SUR VALEUR AJOUTEE"),
    ("05/02/2025", -10.00, "COMMISSION"),
    ("05/02/2025", -536.56, "PAIEMENT FACT TAXES"),
    ("05/02/2025", -59.00, "PAIEMENT FACT TAXES"),
    ("05/02/2025", -6075.00, "VIR. DIGITAL ORDINAIRE"),
    ("03/02/2025", -25.00, "COMMISSION"),
    ("03/02/2025", -25.00, "COMMISSION"),
    ("03/02/2025", -0.50, "TAXE SUR VALEUR AJOUTEE"),
    ("03/02/2025", -6000.00, "VIR. INSTANTANE"),
    ("03/02/2025", -5000.00, "VIR. INSTANTANE"),
    ("03/02/2025", -5000.00, "VIR. INSTANTANE"),
    ("03/02/2025", -9000.00, "VIR. INSTANTANE"),
    ("03/02/2025", -2.50, "TAXE SUR VALEUR AJOUTEE"),
    ("03/02/2025", -2.50, "TAXE SUR VALEUR AJOUTEE"),
    ("03/02/2025", -5.00, "COMMISSION"),
    ("03/02/2025", -2.50, "TAXE SUR VALEUR AJOUTEE"),
    ("03/02/2025", -25.00, "COMMISSION"),
    ("31/01/2025", -15.00, "COMMISSION"),
    ("31/01/2025", -1.50, "TAXE SUR VALEUR AJOUTEE"),
    ("31/01/2025", -25.00, "COMMISSION"),
    ("31/01/2025", -2395.00, "VIR. INSTANTANE"),
    ("31/01/2025", -2.50, "TAXE SUR VALEUR AJOUTEE"),
    ("30/01/2025", -2.50, "TAXE SUR VALEUR AJOUTEE"),
    ("30/01/2025", -25.00, "COMMISSION"),
    ("30/01/2025", -18194.00, "VIR. INSTANTANE"),
]

print(f"\n{'='*80}")
print(f"📊 DIAGNOSTIC DES TRANSACTIONS MANQUANTES")
print(f"{'='*80}\n")

print(f"✅ Transactions réelles dans le PDF: {len(PDF_TRANSACTIONS)}")

# Calculer les totaux réels
debits_pdf = sum(abs(t[1]) for t in PDF_TRANSACTIONS if t[1] < 0)
credits_pdf = sum(t[1] for t in PDF_TRANSACTIONS if t[1] > 0)
difference_pdf = credits_pdf - debits_pdf

print(f"   Débits: {debits_pdf:.2f} MAD")
print(f"   Crédits: {credits_pdf:.2f} MAD")
print(f"   Différence: {difference_pdf:.2f} MAD")
print(f"   Attendu: 288958.40 - 284361.20 = 4597.20 MAD")

if abs(difference_pdf - 4597.20) < 0.01:
    print(f"   ✅ Les totaux du PDF correspondent!")
else:
    print(f"   ⚠️ Écart détecté: {abs(difference_pdf - 4597.20):.2f} MAD")

print(f"\n{'='*80}")
print(f"📊 ANALYSE DES PATTERNS")
print(f"{'='*80}\n")

# Analyser les patterns de ce qui est manquant
by_description = defaultdict(list)
for date, montant, desc in PDF_TRANSACTIONS:
    by_description[desc].append((date, montant))

print(f"Transactions par type de description:\n")
for desc in sorted(by_description.keys()):
    txns = by_description[desc]
    print(f"  {desc:40} → {len(txns):2} transactions, Total: {sum(t[1] for t in txns):10.2f} MAD")

print(f"\n{'='*80}")
print(f"🔍 HYPOTHESIS: TRANSACTIONS COURTES QUE OpenAI OUBLIE")
print(f"{'='*80}\n")

# Grouper par montant pour voir s'il y a un pattern
small_amounts = [t for t in PDF_TRANSACTIONS if abs(t[1]) < 100]
medium_amounts = [t for t in PDF_TRANSACTIONS if 100 <= abs(t[1]) < 1000]
large_amounts = [t for t in PDF_TRANSACTIONS if abs(t[1]) >= 1000]

print(f"Montants < 100 MAD (taxes, commissions): {len(small_amounts)} transactions")
print(f"Montants 100-1000 MAD: {len(medium_amounts)} transactions")
print(f"Montants >= 1000 MAD: {len(large_amounts)} transactions")

print(f"\nOpenAI a extrait: 69 transactions")
print(f"Manquent: {len(PDF_TRANSACTIONS) - 69} transactions")

print(f"\n💡 Si OpenAI manque les petits montants (<100 MAD):")
print(f"   Petits montants = {len(small_amounts)}")
print(f"   69 + (petits ignorés) = {69 + len(small_amounts)} (proche de {len(PDF_TRANSACTIONS)})")

if 69 + len(small_amounts) == len(PDF_TRANSACTIONS):
    print(f"   ✅ C'est ça! OpenAI ignore TOUS les montants < 100 MAD!")
    print(f"\n   Les {len(small_amounts)} transactions manquantes sont:")
    for date, montant, desc in sorted(small_amounts):
        print(f"      {date} | {montant:8.2f} MAD | {desc}")

print(f"\n{'='*80}\n")
