#!/usr/bin/env python
"""
Suppression COMPLÈTE et BRUTE de l'entreprise LAY (191)
Supprime toutes les références dans TOUTES les tables.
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

# Toutes les tables avec entreprise_id - ordre IMPORTANT
tables = [
    # Paiements
    'paiements_effectues_facture',
    'paiements_planifies_facture',
    
    # Réconciliation bancaire
    # 'rapprochement_mouvement',  # N'a pas de entreprise_id
    'rapprochement_bancaire',
    
    # Mouvements bancaires (AVANT les comptes)
    'mouvements_bancaires',
    'comptes_bancaires',
    'banks',
    
    # Commentaires de prestations (AVANT les demandes)
    'commentaires_prestations',  # Referencedemandes_prestations
    
    # Tiers et documents (AVANT facturation)
    'demandes_prestations',
    'prestations_entreprise',
    'dossiers_clients',
    'bons_commande',
    
    # Facturation
    'facturation_facture',
    'factures',
    'devis_facture_templates',
    'devis',
    
    # Comptabilité (ÉCRITURES AVANT JOURNAUX/EXERCICES)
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

with connection.cursor() as cursor:
    print("\n🗑️ Suppression en cascade...")
    
    for table in tables:
        try:
            cursor.execute(f"DELETE FROM {table} WHERE entreprise_id = 191")
            deleted = cursor.rowcount
            if deleted > 0:
                print(f"   ✓ {table:40s} → {deleted:3d} enregistrement(s)")
        except Exception as e:
            error = str(e).split('\n')[0][:60]
            print(f"   ⚠️ {table:40s} → {error}")
    
    # Suppression finale
    print("\n🗑️ Suppression de l'entreprise...")
    try:
        cursor.execute("DELETE FROM entreprises WHERE id = 191")
        print(f"   ✓ Entreprise LAY (191) supprimée")
    except Exception as e:
        print(f"   ❌ ERREUR: {e}")
        sys.exit(1)

print("\n" + "=" * 70)
print("✅ SUPPRESSION COMPLÈTE!")
print("=" * 70)

# Vérification
try:
    Entreprises.objects.get(id=191)
    print("❌ ERREUR: L'entreprise existe encore")
except Entreprises.DoesNotExist:
    print("✅ LAY (191) complètement supprimée")
