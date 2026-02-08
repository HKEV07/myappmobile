#!/usr/bin/env python
"""
Suppression complète de LAY CONSULTING (ID=206)
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from Entreprises.models.Entreprises import Entreprises

entreprise_id = 206

print("=" * 70)
print("🗑️ SUPPRESSION DE LAY CONSULTING (ID=206)")
print("=" * 70)

# Vérifier que l'entreprise existe
try:
    ent = Entreprises.objects.get(id=entreprise_id)
    print(f"\n✓ Entreprise trouvée: {ent.nom}")
except Entreprises.DoesNotExist:
    print(f"\n❌ Entreprise non trouvée!")
    sys.exit(1)

with connection.cursor() as cursor:
    # Lister toutes les tables avec entreprise_id
    cursor.execute("""
    SELECT table_name
    FROM information_schema.columns
    WHERE column_name = 'entreprise_id' AND table_schema = 'public'
    ORDER BY table_name
    """)
    tables = [row[0] for row in cursor.fetchall()]
    
    print(f"\n🗑️ Suppression en cascade ({len(tables)} tables)...")
    
    total_deleted = 0
    for table in tables:
        try:
            cursor.execute(f"DELETE FROM {table} WHERE entreprise_id = %s", [entreprise_id])
            deleted = cursor.rowcount
            if deleted > 0:
                total_deleted += deleted
                print(f"   ✓ {table:40s} → {deleted:4d} enregistrement(s)")
        except Exception as e:
            if 'does not exist' not in str(e).lower() and 'column' not in str(e).lower():
                error = str(e).split('\n')[0][:50]
                print(f"   ⚠️ {table:40s} → {error}")
    
    # Suppression finale de l'entreprise
    print(f"\n🗑️ Suppression de l'entreprise...")
    try:
        cursor.execute("DELETE FROM entreprises WHERE id = %s", [entreprise_id])
        print(f"   ✓ Entreprise supprimée")
    except Exception as e:
        error = str(e).split('\n')[0][:70]
        print(f"   ❌ ERREUR: {error}")
        sys.exit(1)

print("\n" + "=" * 70)
print(f"✅ SUPPRESSION COMPLÈTE! ({total_deleted} enregistrements supprimés)")
print("=" * 70)

# Vérification
try:
    Entreprises.objects.get(id=entreprise_id)
    print("❌ ERREUR: L'entreprise existe encore")
except Entreprises.DoesNotExist:
    print("✅ LAY CONSULTING (206) complètement supprimée")
