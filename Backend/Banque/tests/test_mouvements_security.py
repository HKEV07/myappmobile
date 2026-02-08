# Backend/Banque/tests/test_mouvements_security.py
"""
🧪 Tests de sécurité pour les mouvements bancaires
Vérifie les protections RGPD et anti-abuse

⚠️  NOTE: Ces tests nécessitent une base de données Django et des permissions de création de BD.
Non exécutés en CI en raison des limitations de permissions PostgreSQL.
"""

import pytest
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from Utilisateurs.models.Users import Users
from Entreprises.models import Entreprises
from cabinet.models import Cabinet
from Banque.security import (
    validate_entreprise_id,
    validate_date_range,
    check_entreprise_access_permission,
    rate_limit_check,
)

User = get_user_model()

@pytest.mark.skip(reason="Requires database creation privileges not available in CI")
class TestInputValidation(TestCase):
    """Test la validation stricte des entrées"""
    
    def test_validate_entreprise_id_invalid_string(self):
        """Rejette les strings non-numériques"""
        is_valid, _, error = validate_entreprise_id("'; DROP TABLE mouvements; --")
        assert not is_valid
        assert "invalide" in error
    
    def test_validate_entreprise_id_negative(self):
        """Rejette les IDs négatifs"""
        is_valid, _, error = validate_entreprise_id("-1")
        assert not is_valid
    
    def test_validate_entreprise_id_too_large(self):
        """Rejette les IDs trop grands"""
        is_valid, _, error = validate_entreprise_id("9999999999999")
        assert not is_valid
    
    def test_validate_entreprise_id_empty(self):
        """Rejette les IDs vides"""
        is_valid, _, error = validate_entreprise_id("")
        assert not is_valid
    
    def test_validate_date_range_wrong_format(self):
        """Rejette les formats de date non YYYY-MM-DD"""
        is_valid, _, error = validate_date_range("01/02/2025", "01/03/2025")
        assert not is_valid
    
    def test_validate_date_range_reversed(self):
        """Rejette si date_debut > date_fin"""
        is_valid, _, error = validate_date_range("2025-03-01", "2025-01-01")
        assert not is_valid
    
    def test_validate_date_range_too_long(self):
        """Rejette les plages > 5 ans"""
        is_valid, _, error = validate_date_range("2020-01-01", "2030-01-01")
        assert not is_valid
    
    def test_validate_date_range_valid(self):
        """Accepte les dates valides"""
        is_valid, date_range, error = validate_date_range("2025-01-01", "2025-01-31")
        assert is_valid
        assert date_range is not None


@pytest.mark.skip(reason="Requires database creation privileges not available in CI")
class TestPermissionChecks(TestCase):
    """Test les vérifications de permission"""
    
    def setUp(self):
        # Create test cabinet
        self.cabinet = Cabinet.objects.create(
            denomination="Cabinet Test",
            email="cabinet@test.com"
        )
        
        # Create test entreprises
        self.entreprise1 = Entreprises.objects.create(
            denomination="Entreprise 1",
            cabinet=self.cabinet
        )
        
        self.entreprise2 = Entreprises.objects.create(
            denomination="Entreprise 2",
            cabinet=self.cabinet
        )
        
        # Create test users
        self.direct_user = User.objects.create_user(
            username="direct_user",
            email="direct@test.com",
            password="testpass123"
        )
        self.direct_user.entreprise_id = self.entreprise1.id
        self.direct_user.save()
        
        self.cabinet_user = User.objects.create_user(
            username="cabinet_user",
            email="cabinet@test.com",
            password="testpass123"
        )
        self.cabinet_user.cabinet_id = self.cabinet.id
        self.cabinet_user.role = "comptables"  # Comptable role
        self.cabinet_user.save()
        
        self.other_user = User.objects.create_user(
            username="other_user",
            email="other@test.com",
            password="testpass123"
        )
        self.other_user.entreprise_id = 9999  # Non-existent
        self.other_user.save()
    
    def test_permission_direct_access(self):
        """Utilisateur affilié à l'entreprise peut accéder"""
        perm = check_entreprise_access_permission(self.direct_user, self.entreprise1.id)
        assert perm["authorized"] is True
        assert perm["access_level"] == "direct"
    
    def test_permission_denied_different_enterprise(self):
        """Utilisateur ne peut pas accéder à une autre entreprise"""
        perm = check_entreprise_access_permission(self.direct_user, self.entreprise2.id)
        assert perm["authorized"] is False
    
    def test_permission_cabinet_access(self):
        """Comptable du cabinet peut accéder aux entreprises du cabinet"""
        perm = check_entreprise_access_permission(self.cabinet_user, self.entreprise1.id)
        assert perm["authorized"] is True
        assert perm["access_level"] == "cabinet"
    
    def test_permission_denied_nonexistent_enterprise(self):
        """Rejette si entreprise n'existe pas"""
        perm = check_entreprise_access_permission(self.other_user, 9999)
        assert perm["authorized"] is False


@pytest.mark.skip(reason="Requires database creation privileges not available in CI")
class TestRateLimiting(TestCase):
    """Test le rate limiting"""
    
    def test_rate_limit_not_exceeded(self):
        """Première requête doit être acceptée"""
        result = rate_limit_check(user_id=1, action="test")
        assert result["allowed"] is True
        assert result["requests_remaining"] > 0
    
    def test_rate_limit_increments(self):
        """Compte les requêtes"""
        rate_limit_check(user_id=2, action="test")
        result = rate_limit_check(user_id=2, action="test")
        assert result["requests_remaining"] > 0


@pytest.mark.skip(reason="Requires database creation privileges not available in CI")
class TestMouvementsAPIEndpoint(TestCase):
    """Test l'endpoint GET /api/Banque/afficher_mouvements/"""
    
    def setUp(self):
        self.client = APIClient()
        
        self.cabinet = Cabinet.objects.create(
            denomination="Test Cabinet",
            email="cabinet@test.com"
        )
        
        self.entreprise = Entreprises.objects.create(
            denomination="Test Entreprise",
            cabinet=self.cabinet
        )
        
        self.user = User.objects.create_user(
            username="testuser",
            email="test@test.com",
            password="testpass123"
        )
        self.user.entreprise_id = self.entreprise.id
        self.user.save()
    
    def test_unauthenticated_access_denied(self):
        """Endpoint rejette les requêtes non authentifiées"""
        response = self.client.get(
            reverse('afficher_mouvements'),
            {'entreprise_id': self.entreprise.id}
        )
        assert response.status_code == 401
    
    def test_missing_entreprise_id(self):
        """Endpoint rejette si entreprise_id manquant"""
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse('afficher_mouvements'))
        assert response.status_code == 400
    
    def test_invalid_entreprise_id_format(self):
        """Endpoint rejette format d'entreprise_id invalide"""
        self.client.force_authenticate(user=self.user)
        response = self.client.get(
            reverse('afficher_mouvements'),
            {'entreprise_id': 'invalid'}
        )
        assert response.status_code == 400
    
    def test_unauthorized_enterprise_access(self):
        """Endpoint rejette si utilisateur n'a pas accès à l'entreprise"""
        other_user = User.objects.create_user(
            username="other",
            email="other@test.com",
            password="pass123"
        )
        other_user.entreprise_id = 9999
        other_user.save()
        
        self.client.force_authenticate(user=other_user)
        response = self.client.get(
            reverse('afficher_mouvements'),
            {'entreprise_id': self.entreprise.id}
        )
        assert response.status_code == 403
    
    def test_invalid_date_format(self):
        """Endpoint rejette format de date invalide"""
        self.client.force_authenticate(user=self.user)
        response = self.client.get(
            reverse('afficher_mouvements'),
            {
                'entreprise_id': self.entreprise.id,
                'date_debut': '01/02/2025',  # Invalid format
                'date_fin': '01/03/2025'
            }
        )
        assert response.status_code == 400


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
