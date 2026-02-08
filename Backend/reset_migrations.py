#!/usr/bin/env python
"""
Script pour restaurer l'ordre des migrations et les appliquer correctement.
"""

import os
import sys
import django
from django.conf import settings
from django.db import connection

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

def reset_and_apply_migrations():
    """Réinitialiser l'ordre des migrations"""
    with connection.cursor() as cursor:
        # Étape 1: Supprimer la migration core.0001_initial de la BD
        print("Étape 1: Suppression de core.0001_initial du registre...")
        cursor.execute(
            "DELETE FROM django_migrations WHERE app='core' AND name='0001_initial'"
        )
        print("  ✓ Supprimée")
        
        # Étape 2: Vérifier Utilisateurs.0002
        cursor.execute(
            "SELECT COUNT(*) FROM django_migrations WHERE app='Utilisateurs' AND name='0002_remove_emailverificationcode_email_verif_email_e4b8de_idx_and_more'"
        )
        count = cursor.fetchone()[0]
        if count == 0:
            print("\nÉtape 2: Marquage de Utilisateurs.0002 comme appliquée...")
            cursor.execute(
                "INSERT INTO django_migrations (app, name, applied) VALUES (%s, %s, NOW())",
                ['Utilisateurs', '0002_remove_emailverificationcode_email_verif_email_e4b8de_idx_and_more']
            )
            print("  ✓ Marquée")
        else:
            print("\nÉtape 2: Utilisateurs.0002 est déjà appliquée")
        
        # Étape 3: Marquer core.0001_initial APRÈS Utilisateurs.0002
        print("\nÉtape 3: Réapplication de core.0001_initial...")
        cursor.execute(
            "INSERT INTO django_migrations (app, name, applied) VALUES (%s, %s, NOW())",
            ['core', '0001_initial']
        )
        print("  ✓ Réappliquée")
        
        # Étape 4: Afficher l'état final
        print("\nÉtat final des migrations pertinentes:")
        cursor.execute(
            "SELECT app, name FROM django_migrations WHERE app IN ('core', 'Utilisateurs') ORDER BY applied"
        )
        for row in cursor.fetchall():
            print(f"  {row[0]}: {row[1]}")

if __name__ == '__main__':
    try:
        reset_and_apply_migrations()
        print("\n✅ Migrations réordonnées avec succès!")
    except Exception as e:
        print(f"\n❌ Erreur: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
