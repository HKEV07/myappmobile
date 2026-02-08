#!/usr/bin/env python
"""
Script de suppression complète de l'entreprise LAY (ID=191)
Supprime l'entreprise et TOUTES ses données associées (avec suppression en cascade).
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from core.models.models_tables import Entreprises

entreprise_id = 191

print("🗑️ SUPPRESSION COMPLÈTE DE L'ENTREPRISE LAY (191)")
print("=" * 60)

# Vérifier que l'entreprise existe
try:
    entreprise = Entreprises.objects.get(id=entreprise_id)
    print(f"\n🏢 Entreprise trouvée: {entreprise.nom} (ID={entreprise_id})")
except Entreprises.DoesNotExist:
    print(f"❌ Entreprise {entreprise_id} non trouvée!")
    sys.exit(1)

# Suppression en cascade via SQL direct
print("\n🗑️ Suppression de toutes les données de l'entreprise...")

with connection.cursor() as cursor:
    # Lister toutes les tables qui pourraient avoir une référence à entreprise_id
    tables_to_clean = [
        ('paiements_planifies_facture', 'entreprise_id'),
        ('paiements_planifies_bc', 'entreprise_id'),
        ('releve', 'entreprise_id'),
        ('exercices', 'entreprise_id'),
        ('mouvements_bancaires', 'entreprise_id'),
        ('comptes_bancaires', 'entreprise_id'),
        ('groupe', 'entreprise_id'),
        ('rapprochement_mouvement', None),  # Supprimé via rapprochement_bancaire
        ('rapprochement_bancaire', 'entreprise_id'),
    ]
    
    for table, column in tables_to_clean:
        if column:
            try:
                cursor.execute(f"DELETE FROM {table} WHERE {column} = %s", [entreprise_id])
                deleted = cursor.rowcount
                if deleted > 0:
                    print(f"   ✓ {table}: {deleted} enregistrement(s) supprimé(s)")
            except Exception as e:
                print(f"   ⚠️ {table}: {str(e)} (table peut ne pas exister)")
        else:
            # Cas spécial pour rapprochement_mouvement (supprimé via le cascade)
            pass

# Étape finale: Supprimer l'entreprise
print("\n6️⃣ Suppression de l'entreprise...")
try:
    entreprise.delete()
    print(f"   ✓ Suppression de {entreprise.nom}")
except Exception as e:
    print(f"❌ Erreur lors de la suppression: {e}")
    # Essayer via SQL direct si Django fail
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM entreprises WHERE id = %s", [entreprise_id])
        print(f"   ✓ Suppression via SQL direct")

# Vérification finale
print("\n" + "=" * 60)
print("✅ SUPPRESSION COMPLÈTE TERMINÉE")
print("=" * 60)

# Vérifier que tout est bien supprimé
try:
    ent_check = Entreprises.objects.get(id=entreprise_id)
    print(f"❌ Erreur: L'entreprise existe encore!")
except Entreprises.DoesNotExist:
    print(f"✅ Entreprise LAY (191) complètement supprimée de la base de données!")

