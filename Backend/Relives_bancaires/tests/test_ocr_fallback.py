"""
Tests unitaires pour le fallback regex OCR.
Vérifie que les transactions manquantes par OpenAI sont détectées par regex.
"""
import pytest
from Relives_bancaires.views.ocr_releves_bancaires import (
    extract_transaction_candidates_from_text,
    compare_ai_with_candidates,
    clean_decimal_value
)


class TestCleanDecimalValue:
    """Tests pour le nettoyage des valeurs décimales"""
    
    def test_clean_decimal_basic(self):
        """Test de nettoyage basique"""
        assert clean_decimal_value("1234.56") == "1234.56"
        assert clean_decimal_value("1,234.56") == "1234.56"
        
    def test_clean_decimal_with_spaces(self):
        """Test avec espaces (séparateurs de milliers)"""
        assert clean_decimal_value("1 234.56") == "1234.56"
        assert clean_decimal_value("1 234,56") == "1234.56"
        
    def test_clean_decimal_with_currency(self):
        """Test avec devise"""
        assert clean_decimal_value("1234.56 MAD") == "1234.56"
        assert clean_decimal_value("1234.56 DH") == "1234.56"
        assert clean_decimal_value("1234.56 Dhs") == "1234.56"
        
    def test_clean_decimal_empty(self):
        """Test avec valeur vide"""
        assert clean_decimal_value("") == "0.00"
        assert clean_decimal_value(None) == "0.00"
        
    def test_clean_decimal_invalid(self):
        """Test avec valeur invalide"""
        assert clean_decimal_value("abc") == "0.00"
        assert clean_decimal_value("no-number") == "0.00"


class TestExtractTransactionCandidates:
    """Tests pour l'extraction des candidats de transaction"""
    
    def test_extract_simple_date_amount(self):
        """Test extraction avec date et montant simples"""
        text = """
        19/02/2025 Transfer received 60869.69
        20/02/2025 Withdrawal 1000.00
        """
        candidates = extract_transaction_candidates_from_text(text)
        assert len(candidates) > 0
        # Vérifier que 60869.69 a été extrait
        amounts = [float(c['amount']) for c in candidates]
        assert any(abs(a - 60869.69) < 0.01 for a in amounts)
        
    def test_extract_with_separators(self):
        """Test extraction avec séparateurs de milliers"""
        text = """
        19/02/2025 Large transfer 60 869.69
        20/02/2025 Payment 54 784.70
        """
        candidates = extract_transaction_candidates_from_text(text)
        amounts = [float(c['amount']) for c in candidates]
        # Au moins une des deux valeurs attendues devrait être présente
        has_large = any(abs(a - 60869.69) < 0.01 for a in amounts)
        has_54784 = any(abs(a - 54784.70) < 0.01 for a in amounts)
        assert has_large or has_54784
        
    def test_extract_with_descriptions(self):
        """Test extraction avec descriptions"""
        text = """
        19/02/2025 Transfer to client account 60869.69 MAD
        20/02/2025 Deposit from vendor 54784.70 DH
        """
        candidates = extract_transaction_candidates_from_text(text)
        assert len(candidates) > 0
        for candidate in candidates:
            assert 'date' in candidate
            assert 'amount' in candidate
            assert 'description' in candidate
            
    def test_extract_with_european_format(self):
        """Test extraction format européen (DD/MM/YYYY)"""
        text = """
        19/02/2025 Paiement fournisseur 60.869,69 EUR
        """
        candidates = extract_transaction_candidates_from_text(text)
        assert len(candidates) > 0
        
    def test_extract_empty_text(self):
        """Test avec texte vide"""
        candidates = extract_transaction_candidates_from_text("")
        assert candidates == []
        
    def test_extract_no_transactions(self):
        """Test avec texte sans transactions"""
        text = "This is just some random text without any transactions or dates"
        candidates = extract_transaction_candidates_from_text(text)
        assert len(candidates) == 0


class TestCompareAIWithCandidates:
    """Tests pour la comparaison AI vs Regex"""
    
    def test_compare_perfect_match(self):
        """Test quand AI a tout extrait correctement"""
        ai_transactions = [
            {"montant": "100.00", "date_operation": "19/02/2025"},
            {"montant": "200.00", "date_operation": "20/02/2025"}
        ]
        candidates = [
            {"amount": "100.00", "date": "19/02/2025", "description": "Test"},
            {"amount": "200.00", "date": "20/02/2025", "description": "Test"}
        ]
        comparison = compare_ai_with_candidates(ai_transactions, candidates)
        assert comparison['missing_from_ai'] == 0
        assert comparison['ai_transaction_count'] == 2
        assert comparison['regex_candidate_count'] == 2
        
    def test_compare_missing_transactions(self):
        """Test quand AI a manqué une transaction"""
        ai_transactions = [
            {"montant": "100.00", "date_operation": "19/02/2025"}
        ]
        candidates = [
            {"amount": "100.00", "date": "19/02/2025", "description": "First"},
            {"amount": "60869.69", "date": "19/02/2025", "description": "Missing"}
        ]
        comparison = compare_ai_with_candidates(ai_transactions, candidates)
        assert comparison['missing_from_ai'] == 1
        assert comparison['ai_transaction_count'] == 1
        assert comparison['regex_candidate_count'] == 2
        assert len(comparison['missing_candidates']) == 1
        assert float(comparison['missing_candidates'][0]['amount']) == 60869.69
        
    def test_compare_multiple_missing(self):
        """Test quand AI a manqué plusieurs transactions"""
        ai_transactions = []
        candidates = [
            {"amount": "60869.69", "date": "19/02/2025", "description": "First"},
            {"amount": "54784.70", "date": "19/02/2025", "description": "Second"}
        ]
        comparison = compare_ai_with_candidates(ai_transactions, candidates)
        assert comparison['missing_from_ai'] == 2
        assert comparison['ai_transaction_count'] == 0
        assert comparison['regex_candidate_count'] == 2
        
    def test_compare_with_precision(self):
        """Test comparaison avec arrondi à 2 décimales"""
        ai_transactions = [
            {"montant": "100.001", "date_operation": "19/02/2025"}  # Arrondi à 100.00
        ]
        candidates = [
            {"amount": "100.00", "date": "19/02/2025", "description": "Test"}
        ]
        comparison = compare_ai_with_candidates(ai_transactions, candidates)
        # Devrait être considéré comme match (après arrondi)
        assert comparison['missing_from_ai'] == 0


class TestOCRIntegration:
    """Tests d'intégration simulant un PDF avec transactions manquantes"""
    
    def test_simulate_missing_credits(self):
        """
        Simule le cas réel d'entreprise 191:
        - AI a extrait 50 mouvements DEBIT
        - Mais a manqué 2 mouvements CREDIT: 60869.69 et 54784.70
        """
        # Texte simulant un extrait bancaire réel (partiellement)
        bank_text = """
        RELEVE MENSUEL - FEVRIER 2025
        Compte: 233
        
        Date       Libellé                        Débit      Crédit
        19/02/2025 Transfer to supplier         1234.56
        19/02/2025 Invoice payment             2345.67
        19/02/2025 Salary payment               3456.78
        19/02/2025 CLIENT PAYMENT             60869.69    <- CREDIT MANQUANT
        20/02/2025 Utilities                     567.89
        20/02/2025 Rent                         4567.89
        20/02/2025 VENDOR DEPOSIT              54784.70    <- CREDIT MANQUANT
        """
        
        # AI n'a extrait que les débits
        ai_transactions = [
            {"montant": "1234.56", "date_operation": "19/02/2025", "sens": "DEBIT"},
            {"montant": "2345.67", "date_operation": "19/02/2025", "sens": "DEBIT"},
            {"montant": "3456.78", "date_operation": "19/02/2025", "sens": "DEBIT"},
            {"montant": "567.89", "date_operation": "20/02/2025", "sens": "DEBIT"},
            {"montant": "4567.89", "date_operation": "20/02/2025", "sens": "DEBIT"},
        ]
        
        # Le regex devrait détecter les candidats incluant les crédits
        candidates = extract_transaction_candidates_from_text(bank_text)
        
        # Vérifier que les montants manquants sont dans les candidats
        candidate_amounts = [float(c['amount']) for c in candidates]
        assert any(abs(a - 60869.69) < 0.01 for a in candidate_amounts), \
            f"60869.69 not found in candidates: {candidate_amounts}"
        assert any(abs(a - 54784.70) < 0.01 for a in candidate_amounts), \
            f"54784.70 not found in candidates: {candidate_amounts}"
        
        # Comparaison devrait détecter au moins les 2 crédits manquants
        # (mais peut aussi détecter d'autres candidats non extraits par AI)
        comparison = compare_ai_with_candidates(ai_transactions, candidates)
        assert comparison['missing_from_ai'] >= 2, \
            f"Expected at least 2 missing, got {comparison['missing_from_ai']}"
        
        # Vérifier que les montants manquants sont dans la liste
        missing_amounts = [float(m['amount']) for m in comparison['missing_candidates']]
        assert any(abs(a - 60869.69) < 0.01 for a in missing_amounts), \
            f"60869.69 not in missing: {missing_amounts}"
        assert any(abs(a - 54784.70) < 0.01 for a in missing_amounts), \
            f"54784.70 not in missing: {missing_amounts}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
