#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Diagnostic complet du système d'email"""

import os
import sys
import django
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

print("\n" + "="*70)
print("DIAGNOSTIC COMPLET - SYSTÈME D'EMAIL")
print("="*70)

# ÉTAPE 1: Vérifier les variables d'environnement
print("\n1. VARIABLES D'ENVIRONNEMENT")
print("-" * 70)

azure_conn = os.getenv("AZURE_COMMUNICATION_CONNECTION_STRING")
sender = os.getenv("SENDER_EMAIL")

if azure_conn:
    print(f"✅ AZURE_COMMUNICATION_CONNECTION_STRING: {azure_conn[:50]}...")
else:
    print("❌ AZURE_COMMUNICATION_CONNECTION_STRING: MANQUANT")

if sender:
    print(f"✅ SENDER_EMAIL: {sender}")
else:
    print("❌ SENDER_EMAIL: MANQUANT")

# ÉTAPE 2: Vérifier la table BDD
print("\n2. TABLE EN BASE DE DONNÉES")
print("-" * 70)

from django.db import connection
try:
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_name = 'email_verification_codes'
        """)
        exists = cursor.fetchone()[0]
        if exists:
            print("✅ Table 'email_verification_codes' existe")
            
            # Afficher les données
            cursor.execute("SELECT email, code, is_verified, expires_at FROM email_verification_codes ORDER BY created_at DESC LIMIT 5")
            rows = cursor.fetchall()
            if rows:
                print("\nDerniers codes créés:")
                for email, code, verified, expires in rows:
                    status = "✅ Vérifié" if verified else "❌ En attente"
                    print(f"  {email}: {code} - {status} - Expire: {expires}")
            else:
                print("❌ Aucun code en BDD")
        else:
            print("❌ Table 'email_verification_codes' n'existe PAS")
except Exception as e:
    print(f"❌ Erreur requête BDD: {e}")

# ÉTAPE 3: Tester l'envoi d'email
print("\n3. TEST D'ENVOI D'EMAIL")
print("-" * 70)

try:
    from Utilisateurs.utils.email_sender import send_validation_email
    
    email_test = "test.diagnostic@gmail.com"
    code_test = "999999"
    
    print(f"Envoi d'un email de test à {email_test}...")
    send_validation_email(email_test, code_test)
    print("✅ Email de test envoyé avec succès")
    
except Exception as e:
    print(f"❌ Erreur envoi email: {e}")
    import traceback
    traceback.print_exc()

# ÉTAPE 4: Vérifier le modèle
print("\n4. MODÈLE EMAIL VERIFICATION")
print("-" * 70)

try:
    from Utilisateurs.models.email_verification import EmailVerificationCode
    
    # Tester créer un code
    email_test = "diagnostic@test.com"
    obj = EmailVerificationCode.create_code(email_test, 15)
    print(f"✅ Code créé: {obj.code}")
    
    # Tester vérifier le code
    is_valid, msg = EmailVerificationCode.verify_code(email_test, obj.code)
    print(f"✅ Code vérifié: {is_valid} - {msg}")
    
except Exception as e:
    print(f"❌ Erreur modèle: {e}")
    import traceback
    traceback.print_exc()

# ÉTAPE 5: Vérifier les utilisateurs créés
print("\n5. UTILISATEURS CRÉÉS")
print("-" * 70)

try:
    from Utilisateurs.models import Users
    
    users = Users.objects.all().order_by('-id')[:3]
    if users:
        print(f"Derniers utilisateurs créés:")
        for user in users:
            print(f"  {user.email} - {user.first_name} {user.last_name}")
    else:
        print("❌ Aucun utilisateur en BDD")
        
except Exception as e:
    print(f"❌ Erreur requête Users: {e}")

print("\n" + "="*70)
print("DIAGNOSTIC TERMINÉ")
print("="*70 + "\n")
