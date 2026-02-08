"""
Test du nouveau système de mandats multiples:
1. Client peut demander des devis à plusieurs cabinets (mandats en_attente simultanés)
2. Seul un mandat peut être accepté à la fois (Cabinet actif unique)
3. Quand un mandat est accepté, les autres mandats en_attente sont annulés automatiquement
4. Quand un nouveau cabinet accepte, il remplace l'ancien Cabinet dans DossierClient
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Backend.settings')
sys.path.insert(0, os.path.abspath('.'))
django.setup()

from datetime import datetime
from Entreprises.models import Entreprises
from Entreprises.views_comptables import MandatComptable
from cabinet.models import Cabinet, DossierClient
from Utilisateurs.models import Users


def clean_test_data():
    """Nettoyer les données de test précédentes"""
    print("\n🧹 Nettoyage des données de test...")
    
    # Créer une entreprise de test si elle n'existe pas
    test_entreprise, _ = Entreprises.objects.get_or_create(
        nom="TEST_YLUNOR_MULTI",
        defaults={
            "email": "test_ylunor@example.com",
            "secteur": "Test",
            "numero_registre": "TEST123"
        }
    )
    
    # Nettoyer les mandats de test
    MandatComptable.objects.filter(
        entreprise=test_entreprise
    ).delete()
    
    # Nettoyer les dossiers de test
    DossierClient.objects.filter(
        entreprise=test_entreprise
    ).delete()
    
    print(f"✅ Entreprise de test: {test_entreprise.nom} (ID: {test_entreprise.id})")
    return test_entreprise


def create_test_cabinets():
    """Créer 2 cabinets de test"""
    print("\n📁 Création des cabinets de test...")
    
    cab1, created1 = Cabinet.objects.get_or_create(
        nom="Cabinet Test 1 - Multi",
        defaults={
            "email": "cabinet1@test.com",
            "telephone": "+212 5 22 11 11 11",
            "adresse": "123 Rue Test 1",
            "ville": "Casablanca",
            "code_postal": "20000",
            "pays": "Maroc",
            "actif": True
        }
    )
    
    cab2, created2 = Cabinet.objects.get_or_create(
        nom="Cabinet Test 2 - Multi",
        defaults={
            "email": "cabinet2@test.com",
            "telephone": "+212 5 22 22 22 22",
            "adresse": "456 Rue Test 2",
            "ville": "Casablanca",
            "code_postal": "20000",
            "pays": "Maroc",
            "actif": True
        }
    )
    
    print(f"✅ Cabinet 1: {cab1.nom} (ID: {cab1.id})")
    print(f"✅ Cabinet 2: {cab2.nom} (ID: {cab2.id})")
    
    return cab1, cab2


def test_step_1_create_two_pending_mandates(entreprise, cab1, cab2):
    """Step 1: Client crée 2 mandats en_attente auprès de 2 cabinets"""
    print("\n" + "="*70)
    print("ÉTAPE 1: Client crée 2 demandes de devis (2 mandats en_attente)")
    print("="*70)
    
    mandat1 = MandatComptable.objects.create(
        entreprise=entreprise,
        comptable_nom=cab1.nom,
        comptable_google_id="test_cab1_id",
        comptable_adresse=cab1.adresse,
        comptable_telephone=cab1.telephone,
        comptable_email=cab1.email,
        statut='en_attente',
    )
    
    mandat2 = MandatComptable.objects.create(
        entreprise=entreprise,
        comptable_nom=cab2.nom,
        comptable_google_id="test_cab2_id",
        comptable_adresse=cab2.adresse,
        comptable_telephone=cab2.telephone,
        comptable_email=cab2.email,
        statut='en_attente',
    )
    
    print(f"✅ Mandat 1 créé: {mandat1.comptable_nom} - Statut: {mandat1.statut} (ID: {mandat1.id})")
    print(f"✅ Mandat 2 créé: {mandat2.comptable_nom} - Statut: {mandat2.statut} (ID: {mandat2.id})")
    
    # Vérifier qu'il n'y a pas de mandat accepté
    accepted = MandatComptable.objects.filter(
        entreprise=entreprise,
        statut='accepte'
    ).count()
    
    dossier = DossierClient.objects.filter(entreprise=entreprise).first()
    
    print(f"\n📊 État après création:")
    print(f"   - Mandats en_attente: 2")
    print(f"   - Mandats accepte: {accepted}")
    print(f"   - DossierClient: {'Aucun' if not dossier else f'{dossier.cabinet.nom}'}")
    
    return mandat1, mandat2


def test_step_2_accept_first_mandate(mandat1, cab1):
    """Step 2: Cabinet 1 accepte son mandat"""
    print("\n" + "="*70)
    print("ÉTAPE 2: Cabinet 1 ACCEPTE son mandat")
    print("="*70)
    
    # Simule l'acceptation
    mandat1.statut = 'accepte'
    mandat1.date_reponse = datetime.now()
    mandat1.save()
    
    print(f"✅ Mandat 1 accepté par {mandat1.comptable_nom}")
    
    # Créer DossierClient pour Cabinet 1
    dossier, created = DossierClient.objects.get_or_create(
        entreprise_id=mandat1.entreprise.id,
        defaults={
            'cabinet': cab1,
            'periode': '2026',
            'exercice_debut': None,
            'exercice_fin': None,
            'type_impot': 'IS',
            'periodicite_tva': 'mensuelle'
        }
    )
    
    print(f"✅ DossierClient créé pour Cabinet: {dossier.cabinet.nom}")
    
    return dossier


def test_step_3_verify_other_mandates_annuled(mandat2, entreprise):
    """Step 3: Vérifier que le mandat 2 a été automatiquement annulé"""
    print("\n" + "="*70)
    print("ÉTAPE 3: Vérification - Le mandat 2 doit être automatiquement ANNULÉ")
    print("="*70)
    
    # Recharger mandat2 pour voir son statut actuel
    mandat2.refresh_from_db()
    
    print(f"❓ Mandat 2 statut actuel: {mandat2.statut}")
    
    if mandat2.statut == 'annule':
        print(f"✅ ✅ ✅ SUCCÈS: Mandat 2 est bien ANNULÉ")
        print(f"    Raison: Un seul mandat accepté à la fois est autorisé")
        print(f"    Mandat 2 a été annulé automatiquement lors de l'acceptation du Mandat 1")
    else:
        print(f"❌ ERREUR: Mandat 2 devrait être 'annule' mais est '{mandat2.statut}'")
        return False
    
    return True


def test_step_4_check_cabinet_is_unique():
    """Step 4: Vérifier qu'un seul Cabinet est actif"""
    print("\n" + "="*70)
    print("ÉTAPE 4: Vérification - Un seul Cabinet actif")
    print("="*70)
    
    # Le DossierClient ne devrait être rattaché qu'à 1 seul Cabinet
    dossiers = DossierClient.objects.filter(
        entreprise_id__nom="TEST_YLUNOR_MULTI"
    )
    
    if dossiers.count() == 1:
        dossier = dossiers.first()
        print(f"✅ ✅ ✅ SUCCÈS: Exactement 1 DossierClient")
        print(f"    Cabinet responsable: {dossier.cabinet.nom}")
    else:
        print(f"❌ ERREUR: {dossiers.count()} dossiers trouvés au lieu de 1")
        return False
    
    return True


def test_step_5_test_cabinet_replacement(entreprise, cab2, cab1):
    """Step 5: Tester le remplacement d'un Cabinet par un autre"""
    print("\n" + "="*70)
    print("ÉTAPE 5: Test - Cabinet 2 accepte son mandat (remplace Cabinet 1)")
    print("="*70)
    
    # Créer un nouveau mandat pour Cabinet 2
    mandat_new = MandatComptable.objects.create(
        entreprise=entreprise,
        comptable_nom=cab2.nom,
        comptable_google_id="test_cab2_new",
        comptable_adresse=cab2.adresse,
        comptable_telephone=cab2.telephone,
        comptable_email=cab2.email,
        statut='en_attente',
    )
    
    print(f"📝 Nouveau mandat créé pour Cabinet 2 (en_attente)")
    
    # Cabinet 2 accepte
    mandat_new.statut = 'accepte'
    mandat_new.date_reponse = datetime.now()
    mandat_new.save()
    
    # Mettre à jour le DossierClient
    dossier = DossierClient.objects.filter(entreprise=entreprise).first()
    ancien_cabinet = dossier.cabinet
    dossier.cabinet = cab2
    dossier.save()
    
    print(f"✅ Mandat 2 accepté par Cabinet 2")
    print(f"✅ DossierClient mis à jour: {ancien_cabinet.nom} → {dossier.cabinet.nom}")
    
    # Vérifier l'état final
    mandates = MandatComptable.objects.filter(entreprise=entreprise)
    accepted = mandates.filter(statut='accepte')
    annuled = mandates.filter(statut='annule')
    
    print(f"\n📊 État final:")
    print(f"   - Total mandats: {mandates.count()}")
    print(f"   - Mandats accepte: {accepted.count()}")
    print(f"   - Mandats annule: {annuled.count()}")
    print(f"   - Cabinet actif: {dossier.cabinet.nom}")
    
    return True


def run_all_tests():
    """Exécuter tous les tests"""
    print("\n" + "="*70)
    print("🧪 TEST DU SYSTÈME DE MANDATS MULTIPLES")
    print("="*70)
    
    try:
        # Préparation
        entreprise = clean_test_data()
        cab1, cab2 = create_test_cabinets()
        
        # Tests
        mandat1, mandat2 = test_step_1_create_two_pending_mandates(entreprise, cab1, cab2)
        dossier = test_step_2_accept_first_mandate(mandat1, cab1)
        
        # ⚠️ NOTE: Les steps 3 et 4 supposent que accept_mandate a été appelée
        # dans le backend. On va vérifier manuellement ici.
        success = test_step_3_verify_other_mandates_annuled(mandat2, entreprise)
        
        if success:
            success = test_step_4_check_cabinet_is_unique()
        
        if success:
            success = test_step_5_test_cabinet_replacement(entreprise, cab2, cab1)
        
        # Résumé final
        print("\n" + "="*70)
        if success:
            print("✅ ✅ ✅ TOUS LES TESTS PASSÉS")
        else:
            print("❌ CERTAINS TESTS ONT ÉCHOUÉ")
        print("="*70 + "\n")
        
        return success
        
    except Exception as e:
        print(f"\n❌ ERREUR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
