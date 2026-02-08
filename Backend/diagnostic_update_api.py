#!/usr/bin/env python
"""Test script for testing the update API endpoint directly"""
import os
import django
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from django.middleware.csrf import get_token
from core.models.models_tables import LignesEcritures, EcrituresComptables

# Find a real entry - use the first one we found
first_ligne = LignesEcritures.objects.first()

if not first_ligne:
    print("❌ Aucune ligne trouvée en BDD")
    exit(1)

ecriture = first_ligne.id_ecriture

print(f"✅ Ligne écriture trouvée:")
print(f"  - ID Ligne: {first_ligne.id}")
print(f"  - ID Écriture: {ecriture.id}")
print(f"  - Compte actuel: {first_ligne.compte_comptable}")
print(f"  - Libellé: {first_ligne.libelle_ligne}")
print(f"  - Débit: {first_ligne.debit}")
print(f"  - Crédit: {first_ligne.credit}")

# Test API call
client = Client()

# Get CSRF token
response = client.get('/api/csrf/')
if response.status_code != 200:
    print(f"❌ Erreur CSRF: {response.status_code}")
    exit(1)

csrf_token = response.json().get('csrfToken')
print(f"\n🔐 CSRF Token obtenu: {csrf_token[:20]}... (longueur: {len(csrf_token)})")

# Prepare update payload
payload = {
    'entreprise_id': 191,
    'journal_id': ecriture.journal.id_journal if ecriture.journal else 3,
    'numero_ecriture': ecriture.id,  # Using ID as numero
    'ecritures': [
        {
            'id': first_ligne.id,
            'compte_comptable': '4110',  # Change account to 4110
            'libelle': f'{first_ligne.libelle_ligne} [TEST]',
            'debit': float(first_ligne.debit or 0),
            'credit': float(first_ligne.credit or 0)
        }
    ]
}

print(f"\n📤 Payload à envoyer:")
print(json.dumps(payload, indent=2, default=str))

# Send POST request
print(f"\n🚀 Envoi de la requête POST à /revision/journaux/update/...")
response = client.post(
    '/revision/journaux/update/',
    data=json.dumps(payload),
    content_type='application/json',
    HTTP_X_CSRFTOKEN=csrf_token
)

print(f"📥 Réponse: HTTP {response.status_code}")
try:
    content = response.json() if response.status_code == 200 else response.content.decode()
    print(f"Contenu: {content}")
except:
    print(f"Contenu (text): {response.content.decode()}")

if response.status_code == 200:
    # Verify the update
    updated = LignesEcritures.objects.get(id=first_ligne.id)
    print(f"\n✅ Modification réussie!")
    print(f"  - Ancien compte: {first_ligne.compte_comptable}")
    print(f"  - Nouveau compte: {updated.compte_comptable}")
    print(f"  - Ancien libellé: {first_ligne.libelle_ligne}")
    print(f"  - Nouveau libellé: {updated.libelle_ligne}")
else:
    print(f"\n❌ Erreur: HTTP {response.status_code}")
