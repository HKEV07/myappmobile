#!/usr/bin/env python
"""
Script pour corriger l'ordre des migrations Django.
Résout le problème: "Migration Tva_operations.0001_initial is applied before its dependency core.0001_initial"
"""

import os
import sys
import django
from django.conf import settings
from django.db import connection

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

def fix_migration_order():
    """Marquer core.0001_initial comme appliquée"""
    with connection.cursor() as cursor:
        # Vérifier l'état actuel
        print("État actuel des migrations:")
        cursor.execute('SELECT app, name FROM django_migrations ORDER BY applied')
        for row in cursor.fetchall():
            print(f"  {row[0]}: {row[1]}")
        
        # Vérifier si core.0001_initial est déjà appliquée
        cursor.execute(
            "SELECT COUNT(*) FROM django_migrations WHERE app='core' AND name='0001_initial'"
        )
        if cursor.fetchone()[0] == 0:
            print("\n✓ Marquage de core.0001_initial comme appliquée...")
            cursor.execute(
                "INSERT INTO django_migrations (app, name, applied) VALUES (%s, %s, NOW())",
                ['core', '0001_initial']
            )
            print("  ✓ Insertion réussie")
        else:
            print("\n✓ core.0001_initial est déjà marquée comme appliquée")
        
        # Vérifier l'état après
        print("\nÉtat après correction:")
        cursor.execute("SELECT app, name FROM django_migrations WHERE app IN ('core', 'Tva_operations') ORDER BY applied")
        for row in cursor.fetchall():
            print(f"  {row[0]}: {row[1]}")

if __name__ == '__main__':
    try:
        fix_migration_order()
        print("\n✅ Migration corrigée avec succès!")
    except Exception as e:
        print(f"\n❌ Erreur: {e}", file=sys.stderr)
        sys.exit(1)
