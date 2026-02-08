#!/usr/bin/env python
"""
Suppression avec gestion intelligente des dépendances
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
print("🗑️ SUPPRESSION DE L'ENTREPRISE LAY (191)")
print("=" * 70)

with connection.cursor() as cursor:
    # Phase 1: Nettoyer demandes_prestations ET ses dépendances (commentaires)
    print("\n1️⃣ Nettoyage des demandes_prestations et commentaires...")
    
    # D'abord trouver les IDs des demandes
    cursor.execute("SELECT id FROM demandes_prestations WHERE entreprise_id = 191")
    demande_ids = [row[0] for row in cursor.fetchall()]
    
    # Supprimer les commentaires pour ces demandes
    if demande_ids:
        # Utiliser une boucle pour éviter les problèmes de placeholder
        cursor.execute("DELETE FROM commentaires_prestations WHERE demande_id = ANY(%s)", [demande_ids])
        deleted = cursor.rowcount
        if deleted > 0:
            print(f"   ✓ commentaires_prestations: {deleted} enregistrement(s)")
    
    # Supprimer les demandes elles-mêmes
    cursor.execute("DELETE FROM demandes_prestations WHERE entreprise_id = 191")
    deleted = cursor.rowcount
    if deleted > 0:
        print(f"   ✓ demandes_prestations: {deleted} enregistrement(s)")
    
    # Phase 2: Supprimer toutes les autres références
    print("\n2️⃣ Suppression de tous les enregistrements de LAY...")
    
    tables = [
        'paiements_effectues_facture',
        'paiements_planifies_facture',
        'rapprochement_bancaire',
        'mouvements_bancaires',
        'comptes_bancaires',
        'banks',
        'prestations_entreprise',
        'dossiers_clients',
        'facturation_facture',
        'factures',
        'devis_facture_templates',
        'devis',
        'bons_commande',
        'ecritures_comptables',
        'journaux_comptables',
        'journal_comptes_defaut',
        'plan_comptable',
        'mapping_tiers_sous_compte',
        'exercices',
        'fournisseurs',
        'clients',
        'client_fournisseur',
        'tiers',
        'groupe',
        'company_configurations',
        'utilisateurs_entreprises',
        'auth_userprofile',
        'users',
    ]
    
    total_deleted = 0
    for table in tables:
        try:
            cursor.execute(f"DELETE FROM {table} WHERE entreprise_id = 191")
            deleted = cursor.rowcount
            if deleted > 0:
                total_deleted += deleted
                print(f"   ✓ {table:40s} → {deleted:4d}")
        except Exception as e:
            if 'does not exist' not in str(e).lower() and 'column' not in str(e).lower():
                error = str(e).split('\n')[0][:50]
                print(f"   ⚠️ {table:40s} → {error}")
    
    # Phase 3: Supprimer l'entreprise
    print("\n3️⃣ Suppression de l'entreprise...")
    try:
        cursor.execute("DELETE FROM entreprises WHERE id = 191")
        print(f"   ✓ Entreprise LAY (191) supprimée")
    except Exception as e:
        error = str(e).split('\n')[0][:70]
        print(f"   ❌ ERREUR: {error}")
        sys.exit(1)

print("\n" + "=" * 70)
print(f"✅ SUPPRESSION COMPLÈTE! ({total_deleted} enregistrements supprimés)")
print("=" * 70)

# Vérification
try:
    Entreprises.objects.get(id=191)
    print("❌ ERREUR: L'entreprise existe encore")
except Entreprises.DoesNotExist:
    print("✅ LAY (191) complètement supprimée")
    print("✅ Prêt pour créer une nouvelle entreprise LAY")
