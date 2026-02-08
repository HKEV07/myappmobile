#!/usr/bin/env python
"""
Suppression BRUTE de LAY (191) - désactive les contraintes
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from core.models.models_tables import Entreprises

print("=" * 70)
print("🗑️ SUPPRESSION BRUTE DE L'ENTREPRISE LAY (191)")
print("=" * 70)

with connection.cursor() as cursor:
    print("\n1️⃣ Désactivation des contraintes de clé étrangère...")
    cursor.execute("ALTER TABLE demandes_prestations DISABLE TRIGGER ALL")
    cursor.execute("ALTER TABLE prestations_entreprise DISABLE TRIGGER ALL")
    print("   ✓ Contraintes désactivées")
    
    print("\n2️⃣ Suppression en cascade de tous les enregistrements...")
    
    # Lister toutes les tables avec entreprise_id
    cursor.execute("""
    SELECT table_name
    FROM information_schema.columns
    WHERE column_name = 'entreprise_id' AND table_schema = 'public'
    ORDER BY table_name
    """)
    tables = [row[0] for row in cursor.fetchall()]
    
    total_deleted = 0
    for table in tables:
        try:
            cursor.execute(f"DELETE FROM {table} WHERE entreprise_id = 191")
            deleted = cursor.rowcount
            if deleted > 0:
                total_deleted += deleted
                print(f"   ✓ {table:40s} → {deleted:4d} enregistrement(s)")
        except Exception as e:
            if 'does not exist' not in str(e).lower():
                error = str(e).split('\n')[0][:50]
                print(f"   ⚠️ {table:40s} → {error}")
    
    print("\n3️⃣ Suppression de l'entreprise...")
    try:
        cursor.execute("DELETE FROM entreprises WHERE id = 191")
        print(f"   ✓ Entreprise LAY (191) supprimée")
    except Exception as e:
        error = str(e).split('\n')[0][:70]
        print(f"   ❌ ERREUR: {error}")
        sys.exit(1)
    
    print("\n4️⃣ Réactivation des contraintes...")
    cursor.execute("ALTER TABLE demandes_prestations ENABLE TRIGGER ALL")
    cursor.execute("ALTER TABLE prestations_entreprise ENABLE TRIGGER ALL")
    print("   ✓ Contraintes réactivées")

print("\n" + "=" * 70)
print(f"✅ SUPPRESSION COMPLÈTE! ({total_deleted} enregistrements supprimés)")
print("=" * 70)

# Vérification
try:
    Entreprises.objects.get(id=191)
    print("❌ ERREUR: L'entreprise existe encore")
except Entreprises.DoesNotExist:
    print("✅ LAY (191) complètement supprimée")
