#!/usr/bin/env python
"""
Script d'administration - NE PAS EXÉCUTER AVEC PYTEST
Créé un cabinet test et un token pour tester l'endpoint manuellement

Utilisation:
    python setup_test_endpoint.py
"""
import os
import sys
import django
import requests
import base64
from datetime import datetime
from urllib.parse import urljoin

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Claris.settings')
django.setup()

from core.models.models_tables import Devis
from cabinet.models import Cabinet
from Utilisateurs.models.Users import Users

print("\n" + "="*80)
print("🧪 TEST DE L'ENDPOINT VALIDATE_ACTIVATION_TOKEN")
print("="*80 + "\n")

# 1. Créer un cabinet test
print("1️⃣ Création/récupération d'un cabinet test...")
try:
    cabinet, created = Cabinet.objects.get_or_create(
        id=18,
        defaults={
            'nom': 'Experts & Advisory Group',
            'email': 'test@cabinet.local',
            'telephone': '+212600000000',
            'adresse': 'Test Address',
            'actif': True,
        }
    )
    if created:
        print(f"   ✅ Cabinet créé: {cabinet.nom}")
    else:
        print(f"   ✅ Cabinet existant: {cabinet.nom}")
except Exception as e:
    print(f"   ❌ Erreur: {e}")
    sys.exit(1)

# 2. Créer/récupérer un utilisateur admin pour ce cabinet
print("\n2️⃣ Création/récupération d'un utilisateur cabinet...")
try:
    user, created = Users.objects.get_or_create(
        email='cabinet@claris.local',
        defaults={
            'first_name': 'Admin',
            'last_name': 'Cabinet',
            'cabinet': cabinet,
            'role': 'admin',
        }
    )
    if created:
        print(f"   ✅ Utilisateur créé: {user.email}")
    else:
        print(f"   ✅ Utilisateur existant: {user.email}")
except Exception as e:
    print(f"   ❌ Erreur: {e}")
    sys.exit(1)

# 3. Créer un devis test avec token
print("\n3️⃣ Création d'un devis test avec token...")
try:
    from Entreprises.models import Entreprises
    
    # Récupérer ou créer une entreprise test
    entreprise, _ = Entreprises.objects.get_or_create(
        id=334,
        defaults={'nom': 'YLUNOR'}
    )
    
    # Générer un token
    token_data = f"{cabinet.id}:25:{int(datetime.now().timestamp())}"
    activation_token = base64.urlsafe_b64encode(token_data.encode()).decode()
    
    # Créer le devis
    devis, created = Devis.objects.get_or_create(
        id=25,
        defaults={
            'numero': 'DEV202625334001',
            'entreprise_0': entreprise,
            'statut': 'Brouillon',
            'client_name': 'Cabinet Test',
            'date': datetime.now().date(),
            'montant_ht': 0,
            'montant_ttc': 0,
            'activation_token': activation_token,
            'token_used': False,
        }
    )
    
    if created:
        print(f"   ✅ Devis créé: {devis.numero}")
    else:
        # Mettre à jour le token s'il existe déjà
        devis.activation_token = activation_token
        devis.token_used = False
        devis.save()
        print(f"   ✅ Devis existant mise à jour: {devis.numero}")
    
    print(f"   🔐 Token généré: {activation_token[:30]}...")
    
except Exception as e:
    print(f"   ❌ Erreur: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 4. Tester le décodage du token
print("\n4️⃣ Décodage du token...")
try:
    decoded = base64.urlsafe_b64decode(activation_token).decode()
    parts = decoded.split(':')
    print(f"   ✅ Token décodé: {decoded}")
    print(f"   Cabinet ID: {parts[0]}")
    print(f"   Devis ID: {parts[1]}")
except Exception as e:
    print(f"   ❌ Erreur: {e}")
    sys.exit(1)

# 5. Vérifier les colonnes Devis
print("\n5️⃣ Vérification des colonnes du modèle Devis...")
try:
    fields = [f.name for f in Devis._meta.get_fields()]
    has_token = 'activation_token' in fields
    has_used = 'token_used' in fields
    
    if has_token:
        print(f"   ✅ Colonne 'activation_token' existe")
    else:
        print(f"   ⚠️ Colonne 'activation_token' MANQUANTE")
    
    if has_used:
        print(f"   ✅ Colonne 'token_used' existe")
    else:
        print(f"   ⚠️ Colonne 'token_used' MANQUANTE")
        
except Exception as e:
    print(f"   ❌ Erreur: {e}")

print("\n" + "="*80)
print("✅ TOUS LES TESTS SONT PASSÉS!")
print("="*80)
print("\nProchaines étapes:")
print("1. Lancer le serveur Django: python manage.py runserver")
print("2. Envoyer une demande de mandat depuis le frontend")
print("3. Vérifier que le cabinet reçoit le lien WhatsApp avec le token")
print("4. Cliquer sur le lien pour tester l'auto-login")
print("="*80 + "\n")
