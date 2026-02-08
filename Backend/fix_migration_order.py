#!/usr/bin/env python3
import os
import sys
import django
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
django.setup()

from django.db import connection

print("🔧 Correction de l'historique des migrations...")

with connection.cursor() as cursor:
    # Afficher avant
    cursor.execute("SELECT id, name FROM django_migrations WHERE app='core' AND name IN ('0007_enrichir_comptes_bancaires', '0008_ajouter_fk_comptes_bancaires') ORDER BY id")
    print("\n❌ Avant:")
    for row in cursor.fetchall():
        print(f"  ID={row[0]}: {row[1]}")
    
    # Supprimer tous
    cursor.execute("DELETE FROM django_migrations WHERE app='core' AND (name='0007_enrichir_comptes_bancaires' OR name='0008_ajouter_fk_comptes_bancaires')")
    connection.commit()
    print("\n✅ Supprimés")
    
    # Ré-insérer dans le bon ordre
    cursor.execute("INSERT INTO django_migrations (app, name, applied) VALUES ('core', '0007_enrichir_comptes_bancaires', NOW())")
    cursor.execute("INSERT INTO django_migrations (app, name, applied) VALUES ('core', '0008_ajouter_fk_comptes_bancaires', NOW())")
    connection.commit()
    print("✅ Réinsérés dans le bon ordre")
    
    # Afficher après
    cursor.execute("SELECT id, name FROM django_migrations WHERE app='core' AND name IN ('0007_enrichir_comptes_bancaires', '0008_ajouter_fk_comptes_bancaires') ORDER BY id")
    print("\n✅ Après:")
    for row in cursor.fetchall():
        print(f"  ID={row[0]}: {row[1]}")

print("\n✅ Migration history corrigée!")
