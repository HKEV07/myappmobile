#!/usr/bin/env python3
"""Test simple du flux devis"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import Devis
import json

print("\n✅ TEST: État des devis dans la base de données\n")
print("="*70)

# Compter les devis par statut
print("📊 Devis par statut:")
print("-"*70)
for statut in ["Brouillon", "Réponse en attente", "Accepté", "Refusé", "Approuvé"]:
    count = Devis.objects.filter(statut=statut).count()
    print(f"  {statut}: {count}")

print("\n📋 Devis avec réponse du cabinet:")
print("-"*70)

# Chercher les devis qui ont une réponse
devis_with_response = Devis.objects.exclude(statut="Approuvé").all()
found = False

for d in devis_with_response[:10]:  # Montrer les 10 premiers
    if d.items and d.items.get('cabinet_reponse'):
        found = True
        print(f"\n✅ Devis #{d.numero} (ID: {d.id})")
        print(f"   Statut: {d.statut}")
        print(f"   Cabinet: {d.items.get('cabinet_info', {}).get('nom', 'N/A')}")
        reponse = d.items['cabinet_reponse']
        print(f"   Prestation: {reponse.get('prestation_proposee', '')[:50]}...")
        print(f"   Tarif: {reponse.get('tarif_propose')} MAD")
        print(f"   Réponse reçue le: {reponse.get('date_reponse', '')}")

if not found:
    print("\n❌ Aucun devis avec réponse du cabinet trouvé")
    
    # Afficher les Brouillons pour info
    print("\n📋 Devis en Brouillon (pas encore de réponse):")
    print("-"*70)
    brouillons = Devis.objects.filter(statut="Brouillon")[:5]
    for d in brouillons:
        print(f"  • Devis #{d.numero} (ID: {d.id})")
        if d.items:
            print(f"    Cabinet: {d.items.get('cabinet_info', {}).get('nom', 'N/A')}")

print("\n" + "="*70)
print("✅ Vérification terminée")
print("="*70 + "\n")
