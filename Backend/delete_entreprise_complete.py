#!/usr/bin/env python
"""
Script de suppression COMPLÈTE et DÉFINITIVE de l'entreprise LAY (ID=191)
Supprime l'entreprise dans TOUTES les tables où elle est référencée.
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

print("🗑️ SUPPRESSION COMPLÈTE ET DÉFINITIVE DE L'ENTREPRISE LAY (191)")
print("=" * 70)

# Vérifier que l'entreprise existe
try:
    entreprise = Entreprises.objects.get(id=entreprise_id)
    print(f"\n🏢 Entreprise trouvée: {entreprise.nom} (ID={entreprise_id})")
except Entreprises.DoesNotExist:
    print(f"❌ Entreprise {entreprise_id} non trouvée!")
    sys.exit(1)

# Liste COMPLÈTE des tables avec entreprise_id
# Ordre TRÈS important: dépendances d'abord
tables_to_clean = [
    # Paiements
    'paiements_effectues_facture',      
    'paiements_planifies_facture',      
    
    # Réconciliation
    'rapprochement_mouvement',          
    'rapprochement_bancaire',           
    
    # Banque
    'mouvements_bancaires',             
    'comptes_bancaires',                
    'banks',                            
    
    # Écritures (IMPORTANT: d'abord les écritures, puis les journaux)
    'ecritures_comptables',             
    'journaux_comptables',              
    'journal_comptes_defaut',           
    'plan_comptable',                   
    'mapping_tiers_sous_compte',        
    
    # Facturation
    'facturation_facture',              
    'factures',                         
    'devis_facture_templates',          
    'devis',                            
    'bons_commande',                    
    
    # Dossiers et prestations
    'dossiers_clients',                 
    'demandes_prestations',             
    'prestations_entreprise',           
    
    # Tiers
    'fournisseurs',                     
    'clients',                          
    'client_fournisseur',               
    'tiers',                            
    
    # Configuration
    'exercices',                        
    'groupe',                           
    'company_configurations',           
    'utilisateurs_entreprises',         
    'auth_userprofile',                 
    'users',                            
]

print("\n🗑️ Suppression en cascade de toutes les données...")

with connection.cursor() as cursor:
    for table in tables_to_clean:
        try:
            cursor.execute(f"DELETE FROM {table} WHERE entreprise_id = %s", [entreprise_id])
            deleted = cursor.rowcount
            if deleted > 0:
                print(f"   ✓ {table:40s} : {deleted:4d} enregistrement(s)")
        except Exception as e:
            # Table peut ne pas exister ou avoir un schéma différent
            error_msg = str(e)
            if 'does not exist' in error_msg or 'no such table' in error_msg:
                # Silencieusement ignorer les tables qui n'existent pas
                pass
            else:
                print(f"   ⚠️ {table:40s} : {error_msg[:60]}")

# Étape finale: Supprimer l'entreprise
print("\n🗑️ Suppression de l'entreprise...")
try:
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM entreprises WHERE id = %s", [entreprise_id])
    print(f"   ✓ Suppression de {entreprise.nom}")
except Exception as e:
    print(f"❌ Erreur lors de la suppression: {e}")
    sys.exit(1)

# Vérification finale
print("\n" + "=" * 70)
print("✅ SUPPRESSION COMPLÈTE TERMINÉE")
print("=" * 70)

try:
    ent_check = Entreprises.objects.get(id=entreprise_id)
    print(f"❌ ERREUR: L'entreprise existe encore!")
    sys.exit(1)
except Entreprises.DoesNotExist:
    print(f"✅ Entreprise LAY (191) complètement supprimée de la base de données!")
    print(f"✅ Vous pouvez maintenant créer une nouvelle entreprise LAY.")
