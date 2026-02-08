#!/usr/bin/env python3
"""
Test script pour valider le flux complet de devis:
1. Client demande un devis à un cabinet
2. Cabinet reçoit la demande et soumet une réponse
3. Client voit la réponse sur mon-comptable
"""

import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import Devis
from Entreprises.models import Entreprises
from cabinet.models import Cabinet
from django.test import Client as DjangoClient
from django.contrib.auth.models import User
from Utilisateurs.models import Users
import json

print("\n" + "="*80)
print("🧪 TEST COMPLET DU FLUX DEVIS")
print("="*80 + "\n")

# Test 1: Vérifier qu'il existe des devis en "Brouillon"
print("📝 TEST 1: Vérifier les devis en Brouillon")
print("-" * 50)
brouillon_devis = Devis.objects.filter(statut="Brouillon").first()
if brouillon_devis:
    print(f"✅ Devis trouvé: #{brouillon_devis.numero}")
    print(f"   Entreprise: {brouillon_devis.entreprise_0.nom if brouillon_devis.entreprise_0 else 'N/A'}")
    print(f"   Cabinet info: {brouillon_devis.items.get('cabinet_info', {}) if brouillon_devis.items else {}}")
else:
    print("❌ Aucun devis en Brouillon trouvé")
    print("   Les tests suivants risquent d'échouer\n")
    exit(1)

# Test 2: Simuler la soumission d'une réponse du cabinet
print("\n📝 TEST 2: Soumission d'une réponse du cabinet")
print("-" * 50)

client = DjangoClient()

# Préparer les données
devis_id = brouillon_devis.id
response_data = {
    "prestation_proposee": "Tenue de comptabilité mensuelle + Bilan annuel",
    "tarif_propose": 5000,
    "duree_mission": "12 mois",
    "details_supplementaires": "Factures et pièces justificatives à fournir chaque mois"
}

print(f"Envoi PUT /api/cabinet/devis/{devis_id}/soumettre/")
print(f"Données: {json.dumps(response_data, ensure_ascii=False, indent=2)}")

response = client.put(
    f"/api/cabinet/devis/{devis_id}/soumettre/",
    data=json.dumps(response_data),
    content_type="application/json",
)

print(f"\nStatut HTTP: {response.status_code}")
if response.status_code == 200:
    print("✅ Réponse soumise avec succès!")
    result = json.loads(response.content)
    print(f"   Réponse: {json.dumps(result, ensure_ascii=False, indent=2)[:200]}...")
elif response.status_code == 404:
    print("❌ ERREUR 404: Endpoint non trouvé!")
    print("   L'URL doit être /api/cabinet/devis/{id}/soumettre/")
    print(f"   Réponse: {response.content.decode()[:200]}")
else:
    print(f"❌ ERREUR {response.status_code}")
    print(f"   Réponse: {response.content.decode()[:200]}")

# Test 3: Vérifier que la réponse a bien été sauvegardée
print("\n📝 TEST 3: Vérifier que la réponse a été sauvegardée")
print("-" * 50)

devis = Devis.objects.get(id=devis_id)
print(f"Statut du devis: {devis.statut}")
print(f"Items du devis: {json.dumps(devis.items or {}, ensure_ascii=False, indent=2)}")

if devis.statut == "Réponse en attente":
    print("✅ Statut corrigé à 'Réponse en attente'")
else:
    print(f"⚠️ Statut actuel: {devis.statut} (attendu: Réponse en attente)")

if devis.items and devis.items.get('cabinet_reponse'):
    print("✅ Réponse du cabinet sauvegardée dans items['cabinet_reponse']")
    reponse = devis.items['cabinet_reponse']
    print(f"   - Prestation: {reponse.get('prestation_proposee')}")
    print(f"   - Tarif: {reponse.get('tarif_propose')} MAD")
    print(f"   - Durée: {reponse.get('duree_mission')}")
else:
    print("❌ Réponse du cabinet NOT sauvegardée")

# Test 4: Vérifier que l'endpoint /api/mes-devis/ retourne les réponses
print("\n📝 TEST 4: Vérifier l'endpoint /api/mes-devis/")
print("-" * 50)

if devis.entreprise_0:
    entreprise_id = devis.entreprise_0.id
    response = client.get(
        f"/api/mes-devis/?entreprise_id={entreprise_id}",
    )
    
    print(f"GET /api/mes-devis/?entreprise_id={entreprise_id}")
    print(f"Statut HTTP: {response.status_code}")
    
    if response.status_code == 200:
        result = json.loads(response.content)
        print("✅ Endpoint répond correctement")
        
        # Chercher notre devis dans la réponse
        found_devis = None
        for d in result.get('devis', []):
            if d['id'] == devis_id:
                found_devis = d
                break
        
        if found_devis:
            print(f"✅ Notre devis trouvé dans la réponse")
            if found_devis.get('reponse'):
                print(f"✅ Réponse du cabinet présente dans la réponse:")
                print(f"   {json.dumps(found_devis['reponse'], ensure_ascii=False, indent=2)}")
            else:
                print("❌ Réponse du cabinet NOT présente dans mes-devis")
        else:
            print(f"❌ Notre devis #{devis_id} NOT trouvé dans mes-devis")
            print(f"   Total devis retournés: {len(result.get('devis', []))}")
    else:
        print(f"❌ ERREUR {response.status_code}")
        print(f"   Réponse: {response.content.decode()[:200]}")

print("\n" + "="*80)
print("✅ TESTS TERMINÉS")
print("="*80 + "\n")
