#!/usr/bin/env python3
"""
Script de test pour vérifier que la feature Comptes par Défaut fonctionne correctement
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')

django.setup()

from core.models.models_tables import JournauxComptables, PlanComptable, Entreprises
from Revision.Journaux.models import JournalComptesDefaut
from Revision.Journaux.services.comptes_defaut_service import (
    get_comptes_defaut_journal,
    get_all_comptes_defaut,
    set_comptes_defaut,
    delete_comptes_defaut
)

def print_header(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")

def test_model_exists():
    """Test 1: Vérifier que le modèle existe"""
    print_header("TEST 1: Vérifier l'existence du modèle")
    try:
        table_name = JournalComptesDefaut._meta.db_table
        print(f"✅ Modèle trouvé: {table_name}")
        return True
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def test_create_config():
    """Test 2: Créer une configuration"""
    print_header("TEST 2: Créer une configuration")
    try:
        # Récupérer une entreprise et un journal
        entreprise = Entreprises.objects.first()
        journal = JournauxComptables.objects.first()
        
        if not entreprise or not journal:
            print("❌ Impossible de trouver une entreprise ou un journal")
            return False
        
        # Récupérer deux comptes différents
        comptes = PlanComptable.objects.filter(entreprise=entreprise)[:2]
        
        if len(comptes) < 2:
            print("❌ Impossible de trouver 2 comptes")
            return False
        
        compte_debit = comptes[0]
        compte_credit = comptes[1]
        
        print(f"📌 Entreprise: {entreprise}")
        print(f"📌 Journal: [{journal.code}] {journal.libelle}")
        print(f"📌 Compte Débit: {compte_debit.compte_principal} ({compte_debit.libelle_affiche})")
        print(f"📌 Compte Crédit: {compte_credit.compte_principal} ({compte_credit.libelle_affiche})")
        
        # Créer une configuration
        result, status = set_comptes_defaut(
            journal.id_journal,
            entreprise.id_entreprise,
            compte_debit.id_categorie,
            compte_credit.id_categorie
        )
        
        if status in [200, 201]:
            print(f"\n✅ Configuration créée/mise à jour (Status: {status})")
            print(f"📋 Réponse: {result}")
            return result
        else:
            print(f"❌ Erreur: {result}")
            return None
            
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_retrieve_config(created_config):
    """Test 3: Récupérer une configuration"""
    print_header("TEST 3: Récupérer une configuration")
    try:
        if not created_config:
            print("⏭️  Skipping - Pas de configuration créée")
            return False
        
        journal_id = created_config['data']['id_journal']
        entreprise_id = created_config['data']['entreprise_id']
        
        print(f"📌 Récupération pour Journal ID: {journal_id}, Entreprise ID: {entreprise_id}")
        
        result, status = get_comptes_defaut_journal(journal_id, entreprise_id)
        
        if status == 200 and result:
            print(f"✅ Configuration trouvée (Status: {status})")
            print(f"📋 Données:")
            for key, value in result.items():
                print(f"   {key}: {value}")
            return result
        else:
            print(f"❌ Erreur: {result} (Status: {status})")
            return None
            
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_list_all_configs():
    """Test 4: Lister toutes les configurations"""
    print_header("TEST 4: Lister toutes les configurations")
    try:
        entreprise = Entreprises.objects.first()
        
        if not entreprise:
            print("❌ Impossible de trouver une entreprise")
            return False
        
        print(f"📌 Entreprise: {entreprise}")
        
        result, status = get_all_comptes_defaut(entreprise.id_entreprise)
        
        if status == 200:
            print(f"✅ {len(result)} configuration(s) trouvée(s) (Status: {status})")
            for i, config in enumerate(result, 1):
                print(f"\n   Config #{i}:")
                print(f"   - Journal: [{config['journal_code']}] {config['journal_libelle']}")
                print(f"   - Débit: {config['compte_debit_numero']} ({config['compte_debit_intitule']})")
                print(f"   - Crédit: {config['compte_credit_numero']} ({config['compte_credit_intitule']})")
            return result
        else:
            print(f"❌ Erreur: {result} (Status: {status})")
            return None
            
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_delete_config(created_config):
    """Test 5: Supprimer une configuration"""
    print_header("TEST 5: Supprimer une configuration")
    try:
        if not created_config:
            print("⏭️  Skipping - Pas de configuration créée")
            return False
        
        journal_id = created_config['data']['id_journal']
        entreprise_id = created_config['data']['entreprise_id']
        
        print(f"📌 Suppression pour Journal ID: {journal_id}, Entreprise ID: {entreprise_id}")
        
        result, status = delete_comptes_defaut(journal_id, entreprise_id)
        
        if status == 200:
            print(f"✅ Configuration supprimée (Status: {status})")
            print(f"📋 {result['message']}")
            return True
        else:
            print(f"❌ Erreur: {result} (Status: {status})")
            return False
            
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Exécuter tous les tests"""
    print("\n" + "="*60)
    print("  SUITE DE TESTS: Comptes par Défaut")
    print("="*60)
    
    # Test 1: Vérifier le modèle
    if not test_model_exists():
        print("\n❌ Les tests se sont arrêtés")
        return
    
    # Test 2: Créer une configuration
    created_config = test_create_config()
    
    # Test 3: Récupérer la configuration créée
    retrieved_config = test_retrieve_config(created_config)
    
    # Test 4: Lister toutes les configurations
    all_configs = test_list_all_configs()
    
    # Test 5: Supprimer la configuration
    if created_config:
        test_delete_config(created_config)
    
    # Résumé
    print_header("RÉSUMÉ DES TESTS")
    print("✅ Modèle vérifié")
    print("✅ Création testée" if created_config else "⚠️  Création échouée")
    print("✅ Récupération testée" if retrieved_config else "⚠️  Récupération échouée")
    print("✅ Listage testé" if all_configs is not None else "⚠️  Listage échoué")
    print("\n✅ Suite de tests terminée!\n")

if __name__ == '__main__':
    main()
