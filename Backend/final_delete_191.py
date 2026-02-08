#!/usr/bin/env python
"""
Suppression finale et définitive de l'entreprise LAY (191)
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from core.models.models_tables import Entreprises

print("🗑️ SUPPRESSION FINALE DE LAY (191)")
print("=" * 50)

with connection.cursor() as cursor:
    # Supprimer d'abord les écritures comptables (par entreprise_id)
    print(f"\n1️⃣ Suppression des écritures comptables...")
    cursor.execute("DELETE FROM ecritures_comptables WHERE entreprise_id = 191")
    deleted = cursor.rowcount
    print(f"   ✓ {deleted} écritures comptables supprimées")
    
    # Supprimer les journaux
    print(f"\n2️⃣ Suppression des journaux comptables...")
    cursor.execute("DELETE FROM journaux_comptables WHERE entreprise_id = 191")
    deleted = cursor.rowcount
    print(f"   ✓ {deleted} journaux supprimés")
    
    # Supprimer les exercices
    print(f"\n3️⃣ Suppression des exercices...")
    cursor.execute("DELETE FROM exercices WHERE entreprise_id = 191")
    deleted = cursor.rowcount
    print(f"   ✓ {deleted} exercices supprimés")
    
    # Supprimer l'entreprise
    print(f"\n4️⃣ Suppression de l'entreprise...")
    cursor.execute("DELETE FROM entreprises WHERE id = 191")
    print(f"   ✓ Entreprise supprimée")

print("\n" + "=" * 50)
print("✅ SUPPRESSION COMPLÈTE TERMINÉE!")
print("=" * 50)

# Vérification
try:
    Entreprises.objects.get(id=191)
    print("❌ ERREUR: L'entreprise existe encore")
except Entreprises.DoesNotExist:
    print("✅ Entreprise LAY (191) complètement supprimée")
    print("✅ Prêt pour créer une nouvelle entreprise LAY")
