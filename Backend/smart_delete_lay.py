#!/usr/bin/env python
"""
Suppression INTELLIGENTE de l'entreprise LAY (191)
Découvre automatiquement toutes les tables avec entreprise_id et les supprime.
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
print("🗑️ SUPPRESSION INTELLIGENTE DE L'ENTREPRISE LAY (191)")
print("=" * 70)

# Phase 1: Découvrir toutes les tables avec entreprise_id
with connection.cursor() as cursor:
    cursor.execute("""
    SELECT table_name
    FROM information_schema.columns
    WHERE column_name = 'entreprise_id' AND table_schema = 'public'
    ORDER BY table_name
    """)
    all_tables = [row[0] for row in cursor.fetchall()]
    
    print(f"\n🔍 Trouvé {len(all_tables)} tables avec colonne entreprise_id")

# Phase 2: Supprimer dans l'ordre inverse (dépendances en dernier)
# Commencer par les tables feuilles (celles qui référencent d'autres)
# Terminer par les tables maîtres
priority_order = [
    # Commentaires et petites tables d'abord
    'commentaires_prestations',
    'rapprochement_mouvement',
    'paiements_effectues_facture',
    'paiements_planifies_facture',
    
    # Données liées aux demandes
    'demandes_prestations',
    'prestations_entreprise',
    
    # Mouvements avant comptes
    'mouvements_bancaires',
    'rapprochement_bancaire',
    'comptes_bancaires',
    'banks',
    
    # Documents
    'facturation_facture',
    'factures',
    'devis_facture_templates',
    'devis',
    'bons_commande',
    'dossiers_clients',
    
    # Comptabilité (écritures avant journaux)
    'ecritures_comptables',
    'journaux_comptables',
    'journal_comptes_defaut',
    'plan_comptable',
    'mapping_tiers_sous_compte',
    'exercices',
    
    # Tiers
    'fournisseurs',
    'clients',
    'client_fournisseur',
    'tiers',
    
    # Configuration
    'groupe',
    'company_configurations',
    'utilisateurs_entreprises',
    'auth_userprofile',
    'users',
]

# Ajouter les tables découvertes qui ne sont pas dans priority_order
remaining = [t for t in all_tables if t not in priority_order]
final_order = priority_order + remaining

print("\n🗑️ Suppression en cascade...")

with connection.cursor() as cursor:
    deleted_count = 0
    
    for table in final_order:
        if table not in all_tables:
            continue  # Sauter si la table n'existe pas
            
        try:
            cursor.execute(f"DELETE FROM {table} WHERE entreprise_id = 191")
            deleted = cursor.rowcount
            if deleted > 0:
                deleted_count += deleted
                print(f"   ✓ {table:40s} → {deleted:4d} enregistrement(s)")
        except Exception as e:
            error = str(e).split('\n')[0][:70]
            if 'does not exist' not in error.lower():
                print(f"   ⚠️ {table:40s} → {error}")
    
    # Phase 3: Suppression finale
    print("\n🗑️ Suppression de l'entreprise...")
    try:
        cursor.execute("DELETE FROM entreprises WHERE id = 191")
        print(f"   ✓ Entreprise LAY (191) supprimée")
    except Exception as e:
        error = str(e).split('\n')[0][:70]
        print(f"   ❌ ERREUR: {error}")
        sys.exit(1)

print("\n" + "=" * 70)
print(f"✅ SUPPRESSION COMPLÈTE! ({deleted_count} enregistrements supprimés)")
print("=" * 70)

# Vérification
try:
    Entreprises.objects.get(id=191)
    print("❌ ERREUR: L'entreprise existe encore")
    sys.exit(1)
except Entreprises.DoesNotExist:
    print("✅ LAY (191) complètement supprimée")
    print("✅ Vous pouvez créer une nouvelle entreprise LAY")
