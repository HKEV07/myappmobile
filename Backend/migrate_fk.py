#!/usr/bin/env python
"""
Script pour ajouter les colonnes FK à comptes_bancaires
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Initialiser Django sans charger les apps
import django.conf
if not django.conf.settings.configured:
    django.setup()

from django.db import connection
import psycopg2

print("🔄 Ajout des colonnes FK à comptes_bancaires...")

with connection.cursor() as cursor:
    # Ajouter la colonne journal_id
    try:
        cursor.execute('''
            ALTER TABLE comptes_bancaires 
            ADD COLUMN journal_id INTEGER REFERENCES core_journauxcomptables(id) ON DELETE SET NULL;
        ''')
        print('✅ Colonne journal_id ajoutée')
    except psycopg2.errors.DuplicateColumn:
        print('⚠️  Colonne journal_id existe déjà')
    except Exception as e:
        print(f'❌ Erreur journal_id: {e}')
    
    # Ajouter la colonne compte_banque_id
    try:
        cursor.execute('''
            ALTER TABLE comptes_bancaires 
            ADD COLUMN compte_banque_id INTEGER REFERENCES core_plancomptable(id) ON DELETE SET NULL;
        ''')
        print('✅ Colonne compte_banque_id ajoutée')
    except psycopg2.errors.DuplicateColumn:
        print('⚠️  Colonne compte_banque_id existe déjà')
    except Exception as e:
        print(f'❌ Erreur compte_banque_id: {e}')

print("✅ Migration des FK terminée!")
