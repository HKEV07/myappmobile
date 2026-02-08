#!/usr/bin/env python
"""
Manual test script to simulate CSRF flow:
1. GET /Auth/csrf/ to get token
2. POST /create_devis/ with token
"""
import os
import sys
import django
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')

django.setup()

from django.test import Client, TestCase
from django.contrib.auth.models import User
from Entreprises.models import Entreprises
import json

print("\n" + "="*70)
print("🔐 CSRF FLOW TEST SCRIPT")
print("="*70)

# Setup
client = Client(enforce_csrf_checks=True)
print("\n✅ Using Client with enforce_csrf_checks=True")

# Create or get test user
try:
    user = User.objects.get(username='testcsrfuser')
    print("✅ Using existing test user: testcsrfuser")
except User.DoesNotExist:
    user = User.objects.create_user(
        username='testcsrfuser',
        password='testpass123',
        email='test@test.com'
    )
    print("✅ Created test user: testcsrfuser")

# Create or get test entreprise
try:
    entreprise = Entreprises.objects.get(code="TESTCSRF")
    print("✅ Using existing test entreprise: TESTCSRF")
except Entreprises.DoesNotExist:
    entreprise = Entreprises.objects.create(
        code="TESTCSRF",
        nom_entreprise="Test CSRF Company",
        raison_sociale="Test CSRF SARL",
        forme_juridique="SARL",
        domaine_activite="Test",
        numero_ice="000000",
        numero_tp="000000",
        numero_patente="000000",
        numero_cnss="000000",
        rue_siege="Test Street",
        ville_siege="Casablanca",
        code_postal_siege="20000",
        telephone_siege="+212612345678",
        email_siege="test@test.com",
        utilisateur=user
    )
    print("✅ Created test entreprise: TESTCSRF")

print("\n" + "-"*70)
print("STEP 1: GET /Auth/csrf/ - Fetch CSRF token")
print("-"*70)

response = client.get('/Auth/csrf/')
print(f"Status: {response.status_code}")

if response.status_code != 200:
    print(f"❌ Failed to get CSRF token: {response.content}")
    sys.exit(1)

data = response.json()
csrf_token = data.get('csrftoken', '')
print(f"✅ Token received: {csrf_token[:30]}...")
print(f"   Length: {len(csrf_token)} chars")

if len(csrf_token) != 64:
    print(f"❌ Invalid token length: {len(csrf_token)}, expected 64")
    sys.exit(1)

print(f"✅ Token is valid (64 chars)")

# Check cookies
csrftoken_cookie = None
for cookie_name, cookie_value in client.cookies.items():
    print(f"   Cookie: {cookie_name} = {cookie_value.value[:30]}...")
    if cookie_name == 'csrftoken':
        csrftoken_cookie = cookie_value.value

print("\n" + "-"*70)
print("STEP 2: POST /Facturations/Devis/create_devis/ - Send devis data")
print("-"*70)

# Login first
login_ok = client.login(username='testcsrfuser', password='testpass123')
print(f"Login: {login_ok}")

# Prepare devis data
devis_data = {
    "numero": "DEV-CSRF-TEST",
    "client_name": "Test CSRF Client",
    "date": "2024-01-01",
    "montant_ht": 1000,
    "montant_ttc": 1200,
    "entreprise_id": entreprise.id,
    "articles": [],
    "remise": 0,
    "notes": "Test CSRF"
}

print(f"Data: {json.dumps(devis_data, indent=2)}")

# POST with CSRF token in header
print(f"\nSending POST with headers:")
print(f"   X-CSRFToken: {csrf_token[:30]}... (64 chars)")
print(f"   Content-Type: application/json")
print(f"   Cookie: csrftoken={csrftoken_cookie[:30] if csrftoken_cookie else 'NOT SET'}...")

response = client.post(
    '/Facturations/Devis/create_devis/',
    json.dumps(devis_data),
    content_type='application/json',
    HTTP_X_CSRFTOKEN=csrf_token,
)

print(f"\nResponse Status: {response.status_code}")
print(f"Response Content-Type: {response.get('Content-Type', 'unknown')}")

response_text = response.content.decode('utf-8')
print(f"Response Body: {response_text[:500]}")

if response.status_code in [200, 201]:
    print("\n" + "="*70)
    print("✅ SUCCESS! CSRF flow works correctly!")
    print("="*70)
else:
    print("\n" + "="*70)
    print(f"❌ FAILED with status {response.status_code}")
    print("="*70)

sys.exit(0 if response.status_code in [200, 201] else 1)
