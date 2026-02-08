#!/usr/bin/env python
"""
Suppression DÉFINITIVE de l'entreprise LAY (191)
Gère toutes les dépendances correctement.
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from core.models.models_tables import Entreprises

print("=" * 60)
print("🗑️ SUPPRESSION DÉFINITIVE DE L'ENTREPRISE LAY (191)")
print("=" * 60)

with connection.cursor() as cursor:
    # 1. Récupérer les IDs des exercices
    cursor.execute("SELECT id FROM exercices WHERE entreprise_id = 191")
    exercice_ids = [row[0] for row in cursor.fetchall()]
    
    if exercice_ids:
        print("\n1️⃣ Suppression des écritures comptables...")
        for exc_id in exercice_ids:
            cursor.execute("DELETE FROM ecritures_comptables WHERE exercice_id = %s", [exc_id])
            deleted = cursor.rowcount
            if deleted > 0:
                print(f"   ✓ Exercice {exc_id}: {deleted} écritures")
    
    # 2. Supprimer les journaux
    print("\n2️⃣ Suppression des journaux comptables...")
    cursor.execute("DELETE FROM journaux_comptables WHERE entreprise_id = 191")
    deleted = cursor.rowcount
    print(f"   ✓ {deleted} journaux supprimés")
    
    # 3. Supprimer les exercices
    print("\n3️⃣ Suppression des exercices...")
    cursor.execute("DELETE FROM exercices WHERE entreprise_id = 191")
    deleted = cursor.rowcount
    print(f"   ✓ {deleted} exercices supprimés")
    
    # 4. Supprimer l'entreprise
    print("\n4️⃣ Suppression de l'entreprise...")
    cursor.execute("DELETE FROM entreprises WHERE id = 191")
    print(f"   ✓ Entreprise supprimée")

print("\n" + "=" * 60)
print("✅ SUPPRESSION COMPLÈTE!")
print("=" * 60)

# Vérification
try:
    Entreprises.objects.get(id=191)
    print("❌ ERREUR: L'entreprise existe encore")
    sys.exit(1)
except Entreprises.DoesNotExist:
    print("✅ LAY (191) complètement supprimée")
    print("✅ Prêt pour créer une nouvelle entreprise")
