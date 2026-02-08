#!/usr/bin/env python
"""
Créer la table email_verification_codes directement dans PostgreSQL
"""

import os
import sys
import django
from pathlib import Path

# Configuration Django
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Setup Django
try:
    django.setup()
    print("✅ Django configuré")
except Exception as e:
    print(f"⚠️  Erreur Django setup: {e}")
    print("Tentative de connexion directe à la BDD...")

# Importer la connexion Django
from django.db import connection

print("\n" + "="*70)
print("CRÉATION DE LA TABLE email_verification_codes")
print("="*70 + "\n")

# SQL pour créer la table
sql = """
CREATE TABLE IF NOT EXISTS email_verification_codes (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    code VARCHAR(6) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    is_verified BOOLEAN DEFAULT FALSE,
    verified_at TIMESTAMP NULL,
    attempts INTEGER DEFAULT 0,
    last_attempt TIMESTAMP NULL,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Créer des index pour les performances
CREATE INDEX IF NOT EXISTS idx_email_verification_codes_email 
    ON email_verification_codes(email);
    
CREATE INDEX IF NOT EXISTS idx_email_verification_codes_code 
    ON email_verification_codes(code);
    
CREATE INDEX IF NOT EXISTS idx_email_verification_codes_expires_at 
    ON email_verification_codes(expires_at);
"""

try:
    with connection.cursor() as cursor:
        # Exécuter chaque requête séparément
        for sql_statement in sql.split(';'):
            sql_statement = sql_statement.strip()
            if sql_statement:
                print(f"🔨 Exécution: {sql_statement[:60]}...")
                cursor.execute(sql_statement)
        
        connection.commit()
        print("\n✅ Table créée avec succès!")
        
        # Vérifier que la table existe
        cursor.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_name = 'email_verification_codes'
        """)
        result = cursor.fetchone()
        
        if result:
            print("✅ Vérification: Table 'email_verification_codes' existe maintenant")
        else:
            print("❌ Erreur: Table non trouvée après création")
            
        # Afficher les colonnes
        cursor.execute("""
            SELECT column_name, data_type FROM information_schema.columns 
            WHERE table_name = 'email_verification_codes'
        """)
        columns = cursor.fetchall()
        print("\n📊 Colonnes créées:")
        for col_name, col_type in columns:
            print(f"   - {col_name}: {col_type}")

except Exception as e:
    print(f"\n❌ Erreur: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*70)
print("✅ TABLE CRÉÉE AVEC SUCCÈS!")
print("="*70 + "\n")
