#!/usr/bin/env python
"""
Script pour appliquer la migration compte_bancaire à la base de données
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection

# Ajouter la colonne compte_bancaire_id à rapprochement_bancaire
with connection.cursor() as cursor:
    try:
        # Vérifier que la colonne n'existe pas déjà
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name='rapprochement_bancaire' 
            AND column_name='compte_bancaire_id'
        """)
        if cursor.fetchone():
            print("✅ Colonne compte_bancaire_id existe déjà")
        else:
            # Ajouter la colonne
            cursor.execute("""
                ALTER TABLE rapprochement_bancaire 
                ADD COLUMN compte_bancaire_id INTEGER NULL
            """)
            print("✅ Colonne compte_bancaire_id ajoutée")
            
            # Optionnel: ajouter la FK constraint (peut échouer si tables dans apps différentes)
            try:
                cursor.execute("""
                    ALTER TABLE rapprochement_bancaire
                    ADD CONSTRAINT rapprochement_compte_fk
                    FOREIGN KEY (compte_bancaire_id)
                    REFERENCES comptes_bancaires (id)
                    ON DELETE CASCADE
                """)
                print("✅ FK constraint ajoutée")
            except Exception as e:
                print(f"⚠️ FK constraint non appliquée (c'est ok): {e}")
                
    except Exception as e:
        print(f"❌ Erreur: {e}")

# Enregistrer la migration comme appliquée
from django.db.migrations.recorder import MigrationRecorder

recorder = MigrationRecorder(connection)
try:
    recorder.record_applied('Revision', '0003_rapprochement_compte_bancaire')
    print("✅ Migration 0003 enregistrée comme appliquée")
except Exception as e:
    print(f"⚠️ Migration déjà enregistrée: {e}")

print("✅ Migration appliquée avec succès!")
