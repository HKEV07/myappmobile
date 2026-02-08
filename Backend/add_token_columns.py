#!/usr/bin/env python
"""
Ajouter les colonnes activation_token et token_used à la table devis
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Claris.settings')
django.setup()

from django.db import connection

try:
    with connection.cursor() as cursor:
        # Vérifier les colonnes existantes (PostgreSQL)
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name='devis'
        """)
        columns = [col[0] for col in cursor.fetchall()]
        print("Colonnes existantes:", columns)
        
        # Ajouter les colonnes si elles n'existent pas
        if 'activation_token' not in columns:
            print("Ajout de activation_token...")
            cursor.execute("ALTER TABLE devis ADD COLUMN activation_token VARCHAR(255) UNIQUE")
            print("✅ activation_token ajoutée")
        else:
            print("✅ activation_token existe déjà")
        
        if 'token_used' not in columns:
            print("Ajout de token_used...")
            cursor.execute("ALTER TABLE devis ADD COLUMN token_used BOOLEAN DEFAULT false")
            print("✅ token_used ajoutée")
        else:
            print("✅ token_used existe déjà")

    print("\n✅ Colonnes ajoutées avec succès!")
    
except Exception as e:
    print(f"❌ Erreur: {e}")
    sys.exit(1)
