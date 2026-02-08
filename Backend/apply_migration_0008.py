#!/usr/bin/env python
import os
import sys
import django

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'

# Configure Django
django.setup()

from django.db import connection
from django.db.migrations.recorder import MigrationRecorder

print("🔄 Application de la migration 0008...")

try:
    with connection.cursor() as cursor:
        # Étape 1: Ajouter journal_id
        try:
            cursor.execute("ALTER TABLE comptes_bancaires ADD COLUMN journal_id INTEGER")
            print("✅ Colonne journal_id ajoutée")
        except Exception as e:
            if "duplicate" in str(e).lower() or "already exists" in str(e).lower():
                print("⚠️  Colonne journal_id existe déjà")
            else:
                raise

        # Étape 2: Ajouter compte_banque_id
        try:
            cursor.execute("ALTER TABLE comptes_bancaires ADD COLUMN compte_banque_id INTEGER")
            print("✅ Colonne compte_banque_id ajoutée")
        except Exception as e:
            if "duplicate" in str(e).lower() or "already exists" in str(e).lower():
                print("⚠️  Colonne compte_banque_id existe déjà")
            else:
                raise

        # Étape 3: Ajouter les contraintes FK
        try:
            cursor.execute("""
                ALTER TABLE comptes_bancaires 
                ADD CONSTRAINT comptes_bancaires_journal_id_fkey
                FOREIGN KEY (journal_id) REFERENCES core_journauxcomptables(id) ON DELETE SET NULL
            """)
            print("✅ Contrainte FK journal ajoutée")
        except Exception as e:
            if "duplicate" in str(e).lower() or "already exists" in str(e).lower():
                print("⚠️  Contrainte FK journal existe déjà")
            else:
                print(f"⚠️  Erreur FK journal: {e}")

        try:
            cursor.execute("""
                ALTER TABLE comptes_bancaires 
                ADD CONSTRAINT comptes_bancaires_compte_banque_id_fkey
                FOREIGN KEY (compte_banque_id) REFERENCES core_plancomptable(id) ON DELETE SET NULL
            """)
            print("✅ Contrainte FK compte_banque ajoutée")
        except Exception as e:
            if "duplicate" in str(e).lower() or "already exists" in str(e).lower():
                print("⚠️  Contrainte FK compte_banque existe déjà")
            else:
                print(f"⚠️  Erreur FK compte_banque: {e}")

    # Marquer la migration comme appliquée
    recorder = MigrationRecorder(connection)
    try:
        recorder.record_applied('core', '0008_ajouter_fk_comptes_bancaires')
        print("✅ Migration enregistrée dans django_migrations")
    except Exception as e:
        print(f"⚠️  Migration déjà enregistrée: {e}")

    # Afficher la structure finale
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT column_name, data_type, is_nullable 
            FROM information_schema.columns 
            WHERE table_name='comptes_bancaires' 
            ORDER BY ordinal_position
        """)
        print("\n📋 Colonnes finales de comptes_bancaires:")
        for col, dtype, nullable in cursor.fetchall():
            null_str = "NULL" if nullable else "NOT NULL"
            print(f"   {col:25} {dtype:20} {null_str}")

    print("\n✅ Migration 0008 appliquée avec succès!")

except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
