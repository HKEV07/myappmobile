#!/usr/bin/env python
"""
Marquer la migration 0008 comme appliquée et vérifier l'état
"""
import os
import django
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

try:
    django.setup()
except Exception as e:
    print(f"⚠️  Note: {e}")
    print("Continuant avec la configuration minimale...")

from django.db import connection
from django.db.migrations.recorder import MigrationRecorder

print("🔄 Enregistrement de la migration 0008...")

try:
    with connection.cursor() as cursor:
        # Vérifier que les colonnes existent
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name='comptes_bancaires' 
            AND column_name IN ('journal_id', 'compte_banque_id')
            ORDER BY column_name
        """)
        columns = [row[0] for row in cursor.fetchall()]
        print(f"✅ Colonnes trouvées: {columns}")
        
        if len(columns) == 2:
            # Marquer la migration comme appliquée
            recorder = MigrationRecorder(connection)
            recorder.record_applied('core', '0008_ajouter_fk_comptes_bancaires')
            print("✅ Migration 0008 marquée comme appliquée")
            
            # Afficher l'historique des migrations
            cursor.execute("SELECT app, name FROM django_migrations ORDER BY applied DESC LIMIT 5")
            print("\n📋 Dernieres migrations appliquées:")
            for app, name in cursor.fetchall():
                print(f"   - {app}: {name}")
        else:
            print(f"⚠️  Colonnes manquantes. Trouvées: {columns}")
            print("Les colonnes journal_id et compte_banque_id doivent être ajoutées manuellement.")
            
except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()
