#!/usr/bin/env python
"""Test complet de modification d'écriture via API HTTP"""
import requests
import json

BASE_URL = "http://localhost:8000"

print("=" * 70)
print("TEST COMPLET DE MODIFICATION D'ÉCRITURE")
print("=" * 70)

# Session pour maintenir les cookies
session = requests.Session()

# Step 1: Récupérer le CSRF token
print("\n1️⃣  Récupération du CSRF token...")
try:
    csrf_response = session.get(f"{BASE_URL}/api/csrf/")
    if csrf_response.status_code != 200:
        print(f"❌ Erreur CSRF: {csrf_response.status_code}")
        print(f"   Réponse: {csrf_response.text}")
        exit(1)
    
    csrf_data = csrf_response.json()
    csrf_token = csrf_data.get('csrftoken') or csrf_data.get('csrfToken')
    print(f"✅ CSRF Token obtenu: {csrf_token[:20]}... (longueur: {len(csrf_token)})")
except Exception as e:
    print(f"❌ Erreur: {e}")
    exit(1)

# Step 2: Charger les écritures depuis l'API
print("\n2️⃣  Chargement des écritures...")
try:
    ecritures_response = session.get(
        f"{BASE_URL}/revision/journaux/ecritures/",
        params={
            'date_debut': '2025-01-01',
            'date_fin': '2025-12-31',
            'journal_id': '3',
            'entreprise_id': '191'
        }
    )
    
    if ecritures_response.status_code != 200:
        print(f"❌ Erreur chargement écritures: {ecritures_response.status_code}")
        print(f"   Réponse: {ecritures_response.text}")
        exit(1)
    
    ecritures = ecritures_response.json()
    print(f"✅ {len(ecritures)} écriture(s) chargée(s)")
    
    if not ecritures:
        print("❌ Aucune écriture trouvée")
        exit(1)
    
    first = ecritures[0]
    print(f"   - Première écriture: {first.get('numero_ecriture', first.get('id'))}")
    
except Exception as e:
    print(f"❌ Erreur: {e}")
    exit(1)

# Step 3: Préparer les données de modification
print("\n3️⃣  Préparation des données de modification...")
try:
    # Prendre la première ligne de la première écriture
    lignes = first.get('lignes', [])
    if not lignes:
        print("❌ Pas de lignes d'écriture trouvées")
        exit(1)
    
    premiere_ligne = lignes[0]
    print(f"   - ID ligne: {premiere_ligne.get('id')}")
    print(f"   - Compte avant: {premiere_ligne.get('compte_comptable')}")
    print(f"   - Libellé avant: {premiere_ligne.get('libelle_ligne')}")
    
    # Préparer le payload
    payload = {
        "entreprise_id": "191",
        "journal_id": 3,
        "numero_ecriture": first.get('numero_ecriture', first.get('id')),
        "ecritures": [
            {
                "id": premiere_ligne.get('id'),
                "compte_comptable": "4120",  # Nouveau compte
                "libelle": f"{premiere_ligne.get('libelle_ligne', 'TEST')} [MODIFIÉ]",
                "debit": float(premiere_ligne.get('debit', 0) or 0),
                "credit": float(premiere_ligne.get('credit', 0) or 0),
                "lettrage": ""
            }
        ]
    }
    
    print(f"✅ Payload préparé:")
    print(json.dumps(payload, indent=2))
    
except Exception as e:
    print(f"❌ Erreur préparation: {e}")
    exit(1)

# Step 4: Envoyer la requête de modification
print("\n4️⃣  Envoi de la requête de modification...")
try:
    update_response = session.post(
        f"{BASE_URL}/revision/journaux/update/",
        json=payload,
        headers={
            "X-CSRFToken": csrf_token,
            "Content-Type": "application/json"
        }
    )
    
    print(f"   Status: {update_response.status_code}")
    
    if update_response.status_code == 200:
        result = update_response.json()
        print(f"✅ SUCCÈS!")
        print(f"   Message: {result.get('message')}")
        print(f"   IDs mis à jour: {result.get('updated_ids')}")
    else:
        print(f"❌ Erreur: {update_response.status_code}")
        try:
            error = update_response.json()
            print(f"   Réponse API: {json.dumps(error, indent=2)}")
        except:
            print(f"   Réponse brute: {update_response.text}")
        exit(1)
        
except Exception as e:
    print(f"❌ Erreur requête: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

print("\n" + "=" * 70)
print("✅ TEST RÉUSSI - La modification d'écriture fonctionne!")
print("=" * 70)
