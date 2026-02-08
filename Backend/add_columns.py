#!/usr/bin/env python
"""
Script pour ajouter les colonnes de personnalisation de template aux tables Devis et Factures.
"""
import os
import django
import sys

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection

# Liste des colonnes à ajouter
columns_to_add = {
    'devis': [
        ('template_id', 'INTEGER'),
        ('theme', "VARCHAR(50) DEFAULT 'standard'"),
        ('primary_color', "VARCHAR(7) DEFAULT '#3b82f6'"),
        ('show_tva', 'BOOLEAN DEFAULT TRUE'),
        ('show_intitule', 'BOOLEAN DEFAULT TRUE'),
        ('show_due_date', 'BOOLEAN DEFAULT TRUE'),
        ('show_echance', 'BOOLEAN DEFAULT TRUE'),
    ],
    'facturation_facture': [
        ('template_id', 'INTEGER'),
        ('theme', "VARCHAR(50) DEFAULT 'standard'"),
        ('primary_color', "VARCHAR(7) DEFAULT '#3b82f6'"),
        ('show_tva', 'BOOLEAN DEFAULT TRUE'),
        ('show_intitule', 'BOOLEAN DEFAULT TRUE'),
        ('show_due_date', 'BOOLEAN DEFAULT TRUE'),
        ('show_echance', 'BOOLEAN DEFAULT TRUE'),
    ]
}

def column_exists(cursor, table_name, column_name):
    """Vérifier si une colonne existe dans une table."""
    cursor.execute(f"""
        SELECT EXISTS(
            SELECT 1 FROM information_schema.columns 
            WHERE table_name = %s AND column_name = %s
        )
    """, [table_name, column_name])
    return cursor.fetchone()[0]

def add_columns():
    """Ajouter les colonnes manquantes."""
    with connection.cursor() as cursor:
        for table_name, columns in columns_to_add.items():
            print(f"\n🔍 Vérification de la table: {table_name}")
            
            for column_name, column_type in columns:
                if column_exists(cursor, table_name, column_name):
                    print(f"   ✅ {column_name} existe déjà")
                else:
                    print(f"   ➕ Ajout de {column_name}...")
                    try:
                        cursor.execute(f"""
                            ALTER TABLE {table_name}
                            ADD COLUMN {column_name} {column_type}
                        """)
                        print(f"   ✅ {column_name} ajoutée avec succès")
                    except Exception as e:
                        print(f"   ❌ Erreur lors de l'ajout de {column_name}: {e}")
                        return False
    
    print("\n✅ Toutes les colonnes ont été ajoutées avec succès!")
    return True

if __name__ == '__main__':
    try:
        if add_columns():
            sys.exit(0)
        else:
            sys.exit(1)
    except Exception as e:
        print(f"❌ Erreur: {e}")
        sys.exit(1)
