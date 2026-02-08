#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Entreprises.models import Entreprises
from Utilisateurs.models import Users

# Créer une nouvelle entreprise de test
test_entreprise = Entreprises.objects.create(
    nom="TEST ENTREPRISE 2026",
    email="test@test-enterprise.com",
    telephone="+212 6 12 34 56 78",
    adresse="Test Address",
    statut="actif"
)

print(f"✅ Entreprise créée: {test_entreprise.nom} (ID: {test_entreprise.id})")

# Créer un utilisateur pour cette entreprise
user = Users.objects.create(
    first_name="Test",
    last_name="User",
    email="test.user@test-enterprise.com",
    phone="+212 6 12 34 56 78",
    role="user",
    company_name="TEST ENTREPRISE 2026",
    entreprise_id=test_entreprise.id
)

print(f"✅ Utilisateur créé: {user.email} (ID: {user.id})")
print(f"\n📌 Testez le flux avec:")
print(f"   - Entreprise ID: {test_entreprise.id}")
print(f"   - Email: test.user@test-enterprise.com")
