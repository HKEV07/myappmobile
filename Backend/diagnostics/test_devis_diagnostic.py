#!/usr/bin/env python3
"""
Test de diagnostic complet du flux devis
Vérifie si les réponses sont bien sauvegardées et retournées
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import Devis
from Entreprises.models import Entreprises
import json
from datetime import datetime

print("\n" + "="*80)
print("🔍 DIAGNOSTIC FLUX DEVIS - RÉPONSES DU CABINET")
print("="*80 + "\n")

# Test 1: Compter les devis par statut
print("📊 TEST 1: État des devis en base de données")
print("-"*80)

for statut in ["Brouillon", "Réponse en attente", "Accepté", "Refusé", "Approuvé"]:
    count = Devis.objects.filter(statut=statut).count()
    print(f"  {statut}: {count}")

# Test 2: Chercher les devis avec réponse du cabinet
print("\n📋 TEST 2: Devis avec réponse du cabinet")
print("-"*80)

all_devis = Devis.objects.all().order_by('-date_creation')[:20]
devis_with_response = []

for d in all_devis:
    if d.items and d.items.get('cabinet_reponse'):
        devis_with_response.append(d)
        print(f"\n✅ TROUVÉ: Devis #{d.numero} (ID: {d.id})")
        print(f"   Statut: {d.statut}")
        print(f"   Entreprise: {d.entreprise_0.nom if d.entreprise_0 else 'N/A'}")
        print(f"   Cabinet info: {d.items.get('cabinet_info', {}).get('nom', 'N/A')}")
        
        reponse = d.items['cabinet_reponse']
        print(f"   --- RÉPONSE CABINET ---")
        print(f"   Prestation: {reponse.get('prestation_proposee', '')[:50]}")
        print(f"   Tarif: {reponse.get('tarif_propose')} MAD")
        print(f"   Durée: {reponse.get('duree_mission', '')}")
        print(f"   Date réponse: {reponse.get('date_reponse', '')}")

if not devis_with_response:
    print("❌ AUCUN devis avec réponse du cabinet trouvé!")
    print("\n   Devis existants:")
    for d in all_devis[:5]:
        print(f"   • Devis #{d.numero} - Statut: {d.statut} - Items: {bool(d.items)}")

# Test 3: Tester l'endpoint /api/mes-devis/
print("\n\n🌐 TEST 3: Endpoint /api/mes-devis/")
print("-"*80)

from django.test import Client as DjangoClient

client = DjangoClient()

# Chercher une entreprise avec des devis
entreprise_with_devis = None
for d in Devis.objects.all():
    if d.entreprise_0:
        entreprise_with_devis = d.entreprise_0
        break

if entreprise_with_devis:
    print(f"Test avec entreprise: {entreprise_with_devis.nom} (ID: {entreprise_with_devis.id})")
    
    response = client.get(f"/api/mes-devis/?entreprise_id={entreprise_with_devis.id}")
    print(f"HTTP Status: {response.status_code}")
    
    if response.status_code == 200:
        data = json.loads(response.content)
        print(f"✅ Endpoint répond correctement")
        print(f"Total devis retournés: {len(data.get('devis', []))}")
        
        # Chercher un devis avec réponse
        for d in data.get('devis', []):
            if d.get('reponse'):
                print(f"\n✅ DEVIS AVEC RÉPONSE RETOURNÉ:")
                print(f"   Numéro: {d.get('numero')}")
                print(f"   Statut: {d.get('statut')}")
                print(f"   Réponse: {json.dumps(d.get('reponse'), ensure_ascii=False, indent=2)[:200]}")
        
        # Afficher les devis retournés
        if len(data.get('devis', [])) > 0:
            print(f"\n📋 Devis retournés par l'API:")
            for d in data.get('devis', [])[:5]:
                print(f"   • #{d.get('numero')} - {d.get('statut')} - Réponse: {bool(d.get('reponse'))}")
        else:
            print("❌ Aucun devis retourné par l'API (hors 'Brouillon')")
    else:
        print(f"❌ Erreur HTTP {response.status_code}")
        print(f"Réponse: {response.content.decode()[:200]}")
else:
    print("❌ Aucune entreprise avec devis trouvée")

# Test 4: Vérifier la structure de la base de données
print("\n\n💾 TEST 4: Inspection détaillée des devis")
print("-"*80)

recent_devis = Devis.objects.all().order_by('-date_creation')[:10]
for d in recent_devis:
    print(f"\n📄 Devis #{d.numero} (ID: {d.id})")
    print(f"   Statut: {d.statut}")
    print(f"   Entreprise: {d.entreprise_0.nom if d.entreprise_0 else 'None'}")
    print(f"   Montant: {d.montant_ttc} MAD")
    
    if d.items:
        print(f"   Items keys: {list(d.items.keys())}")
        if 'cabinet_reponse' in d.items:
            print(f"   ✅ cabinet_reponse EXISTE")
            print(f"      {json.dumps(d.items['cabinet_reponse'], ensure_ascii=False)[:100]}")
        else:
            print(f"   ❌ cabinet_reponse n'existe PAS")
    else:
        print(f"   ❌ items est NULL/vide")

print("\n" + "="*80)
print("✅ DIAGNOSTIC TERMINÉ")
print("="*80 + "\n")
