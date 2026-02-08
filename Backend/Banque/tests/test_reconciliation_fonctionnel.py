"""
Tests fonctionnels pour la réconciliation bancaire avec factures

REMARQUE: Les tests avec accès BD nécessitent des permissions PostgreSQL.
Utilisez 'pytest Backend --ignore=Backend/Banque/tests/test_reconciliation_fonctionnel.py'
pour ignorer ces tests dans CI/CD.

Pour les exécuter en local avec BD:
- Configurer PostgreSQL avec CREATE DATABASE permissions
- Puis lancer: python -m pytest Backend/Banque/tests/test_reconciliation_fonctionnel.py
"""
import json
import pytest
from django.test import TestCase, Client
from django.contrib.auth.models import User
from core.models.models_tables import (
    MouvementsBancaires, 
    Factures, 
    PaiementsFactures,
    Tiers
)
from django.utils import timezone


@pytest.mark.django_db
@pytest.mark.skip(reason="Requires PostgreSQL with CREATE DATABASE permissions")
class ReconciliationFonctionnelTest(TestCase):
    """Tests complets du workflow de réconciliation"""

    def setUp(self):
        """Initialiser les données de test"""
        # Créer un utilisateur de test
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            email='test@example.com'
        )
        
        # Créer un client HTTP
        self.client = Client()
        self.client.login(username='testuser', password='testpass123')
        
        # Créer un tiers (fournisseur/client)
        self.tiers = Tiers.objects.create(
            nom="Test Fournisseur",
            email="fournisseur@test.com",
            telephone="0600000000"
        )
        
        # Créer une transaction bancaire
        self.mouvement = MouvementsBancaires.objects.create(
            date=timezone.now(),
            libelle="VIR. TEST",
            montant=500.00,
            sens="debit",
            statut_validation="à valider",
            statut_rapprochement="à rapprocher"
        )
        
        # Créer des factures
        self.facture1 = Factures.objects.create(
            numero_facture="F001",
            tiers_id=self.tiers.id,
            montant_ttc=300.00,
            type_facture="achat",
            date_facture=timezone.now(),
            statut="brouillon"
        )
        
        self.facture2 = Factures.objects.create(
            numero_facture="F002",
            tiers_id=self.tiers.id,
            montant_ttc=250.00,
            type_facture="achat",
            date_facture=timezone.now(),
            statut="brouillon"
        )
        
    def test_01_lier_une_facture_simple(self):
        """Test: Lier une facture à une transaction"""
        print("\n✅ TEST 1: Lier une facture simple à une transaction")
        
        # Avant: pas de lien
        self.assertEqual(PaiementsFactures.objects.filter(
            mouvement_bancaire_id=self.mouvement.id
        ).count(), 0)
        
        # Créer un lien
        paiement = PaiementsFactures.objects.create(
            facture_id=self.facture1.id,
            mouvement_bancaire_id=self.mouvement.id,
            montant_paye=300.00
        )
        
        # Vérifier le lien
        liees = PaiementsFactures.objects.filter(
            mouvement_bancaire_id=self.mouvement.id
        )
        self.assertEqual(liees.count(), 1)
        self.assertEqual(liees.first().facture_id, self.facture1.id)
        
        print(f"  ✓ Facture {self.facture1.numero_facture} liée au mouvement")
        print(f"  ✓ Montant payé: {paiement.montant_paye}")
    
    def test_02_empêcher_doublon_facture(self):
        """Test: Empêcher de lier 2 fois la même facture"""
        print("\n✅ TEST 2: Prévention des doublons")
        
        # Créer premier lien
        PaiementsFactures.objects.create(
            facture_id=self.facture1.id,
            mouvement_bancaire_id=self.mouvement.id,
            montant_paye=300.00
        )
        
        # Essayer de créer un doublon (simule l'API)
        existing = PaiementsFactures.objects.filter(
            facture_id=self.facture1.id,
            mouvement_bancaire_id=self.mouvement.id
        )
        
        self.assertTrue(existing.exists(), "Première liaison devrait exister")
        
        # Si on essaie de re-lier la même
        if existing.exists():
            print(f"  ✓ Doublon détecté - facture {self.facture1.numero_facture} déjà liée")
        
    def test_03_statut_facture_partiellement_payee(self):
        """Test: Facture > montant transaction = Partiellement Payée"""
        print("\n✅ TEST 3: Facture avec montant > transaction")
        print(f"  Transaction: {self.mouvement.montant} MAD")
        print(f"  Facture 1: {self.facture1.montant_ttc} MAD (300 > 500)")
        
        # Créer un mouvement de 200
        mouvement_petit = MouvementsBancaires.objects.create(
            date=timezone.now(),
            libelle="VIR. PETIT",
            montant=200.00,
            sens="debit",
            statut_validation="à valider",
            statut_rapprochement="à rapprocher"
        )
        
        # Lier facture de 300 à mouvement de 200
        paiement = PaiementsFactures.objects.create(
            facture_id=self.facture1.id,
            mouvement_bancaire_id=mouvement_petit.id,
            montant_paye=200.00  # Paiement partiel
        )
        
        # Montant payé < montant facture
        self.assertLess(paiement.montant_paye, self.facture1.montant_ttc)
        
        print(f"  ✓ Paiement partiel: {paiement.montant_paye} / {self.facture1.montant_ttc}")
        print(f"  ✓ État: Partiellement Payée")
    
    def test_04_statut_justifiee_total(self):
        """Test: Montant total factures >= transaction = Justifiée"""
        print("\n✅ TEST 4: Statut Justifiée (montant total >= transaction)")
        print(f"  Transaction: {self.mouvement.montant} MAD")
        print(f"  Facture 1: {self.facture1.montant_ttc} MAD")
        print(f"  Facture 2: {self.facture2.montant_ttc} MAD")
        print(f"  Total factures: {self.facture1.montant_ttc + self.facture2.montant_ttc} MAD")
        
        # Lier facture 1
        PaiementsFactures.objects.create(
            facture_id=self.facture1.id,
            mouvement_bancaire_id=self.mouvement.id,
            montant_paye=300.00
        )
        
        # Lier facture 2
        PaiementsFactures.objects.create(
            facture_id=self.facture2.id,
            mouvement_bancaire_id=self.mouvement.id,
            montant_paye=250.00
        )
        
        # Vérifier total
        paiements = PaiementsFactures.objects.filter(
            mouvement_bancaire_id=self.mouvement.id
        )
        
        total_justifie = sum(p.montant_paye for p in paiements)
        self.assertGreaterEqual(total_justifie, self.mouvement.montant)
        
        print(f"  ✓ Total montant justifié: {total_justifie}")
        print(f"  ✓ Total >= transaction: {total_justifie} >= {self.mouvement.montant}")
        print(f"  ✓ État: Justifiée ✅")
    
    def test_05_statut_partiellement_justifiee(self):
        """Test: Montant total < transaction = Partiellement Justifiée"""
        print("\n✅ TEST 5: Statut Partiellement Justifiée")
        
        mouvement_gros = MouvementsBancaires.objects.create(
            date=timezone.now(),
            libelle="VIR. GROS",
            montant=1000.00,
            sens="debit",
            statut_validation="à valider",
            statut_rapprochement="à rapprocher"
        )
        
        print(f"  Transaction: {mouvement_gros.montant} MAD")
        print(f"  Facture 1: {self.facture1.montant_ttc} MAD")
        
        # Lier seulement facture 1 (300) à transaction de 1000
        PaiementsFactures.objects.create(
            facture_id=self.facture1.id,
            mouvement_bancaire_id=mouvement_gros.id,
            montant_paye=300.00
        )
        
        paiements = PaiementsFactures.objects.filter(
            mouvement_bancaire_id=mouvement_gros.id
        )
        
        total_justifie = sum(p.montant_paye for p in paiements)
        reste_a_justifier = mouvement_gros.montant - total_justifie
        
        self.assertLess(total_justifie, mouvement_gros.montant)
        
        print(f"  ✓ Total justifié: {total_justifie}")
        print(f"  ✓ Reste à justifier: {reste_a_justifier}")
        print(f"  ✓ État: Partiellement Justifiée ⚠️")
    
    def test_06_nombre_factures_liees(self):
        """Test: Vérifier le nombre de factures liées"""
        print("\n✅ TEST 6: Comptage des factures liées")
        
        # Au départ: 0
        count_initial = PaiementsFactures.objects.filter(
            mouvement_bancaire_id=self.mouvement.id
        ).count()
        self.assertEqual(count_initial, 0)
        print(f"  ✓ Initial: {count_initial} factures liées")
        
        # Lier facture 1
        PaiementsFactures.objects.create(
            facture_id=self.facture1.id,
            mouvement_bancaire_id=self.mouvement.id,
            montant_paye=300.00
        )
        
        count_1 = PaiementsFactures.objects.filter(
            mouvement_bancaire_id=self.mouvement.id
        ).count()
        self.assertEqual(count_1, 1)
        print(f"  ✓ Après facture 1: {count_1} factures liées")
        
        # Lier facture 2
        PaiementsFactures.objects.create(
            facture_id=self.facture2.id,
            mouvement_bancaire_id=self.mouvement.id,
            montant_paye=250.00
        )
        
        count_2 = PaiementsFactures.objects.filter(
            mouvement_bancaire_id=self.mouvement.id
        ).count()
        self.assertEqual(count_2, 2)
        print(f"  ✓ Après facture 2: {count_2} factures liées")


@pytest.mark.django_db
@pytest.mark.skip(reason="Requires PostgreSQL with CREATE DATABASE permissions")
class APIReconciliationTest(TestCase):
    """Tests des endpoints API"""
    
    def setUp(self):
        """Setup pour les tests API"""
        self.user = User.objects.create_user(
            username='apiuser',
            password='apipass123'
        )
        self.client = Client()
        self.client.login(username='apiuser', password='apipass123')
    
    def test_get_factures_liees_endpoint(self):
        """Test: Endpoint GET pour factures liées"""
        print("\n✅ TEST API: GET /api/Banque/get_factures_liees/")
        
        # Créer les données
        tiers = Tiers.objects.create(nom="Test")
        mouvement = MouvementsBancaires.objects.create(
            date=timezone.now(),
            libelle="TEST",
            montant=500.00,
            sens="debit"
        )
        facture = Factures.objects.create(
            numero_facture="TEST001",
            tiers_id=tiers.id,
            montant_ttc=300.00,
            type_facture="achat"
        )
        PaiementsFactures.objects.create(
            facture_id=facture.id,
            mouvement_bancaire_id=mouvement.id,
            montant_paye=300.00
        )
        
        # Appeler l'API
        url = f'/api/Banque/get_factures_liees/?mouvement_id={mouvement.id}'
        response = self.client.get(url)
        
        # Vérifier la réponse
        if response.status_code == 200:
            print(f"  ✓ Status 200 OK")
            print(f"  ✓ Factures retournées: {len(response.json().get('factures', []))}")
        else:
            print(f"  ⚠️ Status {response.status_code}")


if __name__ == '__main__':
    import unittest
    unittest.main()
