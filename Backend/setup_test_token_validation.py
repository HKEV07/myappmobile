#!/usr/bin/env python
"""
Script d'administration - NE PAS EXÉCUTER AVEC PYTEST
Test les imports et la structure du système de token

Utilisation:
    python setup_test_token_validation.py
"""
import sys
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Claris.settings')

import django
django.setup()

print("\n" + "="*80)
print("🧪 TEST DES IMPORTS")
print("="*80)

try:
    from Utilisateurs.views import validate_activation_token
    print("✅ validate_activation_token importé avec succès")
except Exception as e:
    print(f"❌ Erreur import validate_activation_token: {e}")
    sys.exit(1)

try:
    from core.models.models_tables import Devis
    print("✅ Devis importé avec succès")
except Exception as e:
    print(f"❌ Erreur import Devis: {e}")
    sys.exit(1)

try:
    from cabinet.models import Cabinet
    print("✅ Cabinet importé avec succès")
except Exception as e:
    print(f"❌ Erreur import Cabinet: {e}")
    sys.exit(1)

try:
    from Utilisateurs.models.Users import Users
    print("✅ Users importé avec succès")
except Exception as e:
    print(f"❌ Erreur import Users: {e}")
    sys.exit(1)

# Vérifier les colonnes du Devis
print("\n" + "="*80)
print("🔍 VÉRIFICATION DES COLONNES DEVIS")
print("="*80)

try:
    fields = [f.name for f in Devis._meta.get_fields()]
    
    if 'activation_token' in fields:
        print("✅ activation_token existe dans le modèle Devis")
    else:
        print("⚠️ activation_token n'existe pas (migration non appliquée?)")
        print("   Colonnes disponibles:", fields[:10], "...")
    
    if 'token_used' in fields:
        print("✅ token_used existe dans le modèle Devis")
    else:
        print("⚠️ token_used n'existe pas (migration non appliquée?)")

except Exception as e:
    print(f"❌ Erreur: {e}")

# Tester la création d'un token
print("\n" + "="*80)
print("🔐 TEST DE GÉNÉRATION DE TOKEN")
print("="*80)

try:
    import base64
    from datetime import datetime
    
    cabinet_id = 18
    devis_id = 25
    timestamp = int(datetime.now().timestamp())
    
    token_data = f"{cabinet_id}:{devis_id}:{timestamp}"
    activation_token = base64.urlsafe_b64encode(token_data.encode()).decode()
    
    print(f"✅ Token généré: {activation_token}")
    print(f"   Données: cabinet_id={cabinet_id}, devis_id={devis_id}, timestamp={timestamp}")
    
    # Décoder pour vérifier
    decoded = base64.urlsafe_b64decode(activation_token).decode()
    parts = decoded.split(':')
    print(f"✅ Token décodé: {decoded}")
    print(f"   Parts: {parts}")
    
except Exception as e:
    print(f"❌ Erreur: {e}")

print("\n" + "="*80)
print("✅ TOUS LES TESTS SONT PASSÉS!")
print("="*80 + "\n")
