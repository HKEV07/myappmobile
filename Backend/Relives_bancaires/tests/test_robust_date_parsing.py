"""
Tests pour la robustesse du parsing de dates.
Vérifie que parse_date_str supporte divers formats.
"""
import pytest
from datetime import date
from Relives_bancaires.services.inserer_releve_complet import parse_date_str


class TestParseDateStr:
    """Tests pour le parsing de dates robuste"""
    
    def test_parse_basic_french_format(self):
        """DD/MM/YYYY format"""
        result = parse_date_str("19/02/2025")
        assert result == date(2025, 2, 19)
        
    def test_parse_with_spaces(self):
        """DD MM YYYY format (espaces)"""
        result = parse_date_str("19 02 2025")
        assert result == date(2025, 2, 19)
        
    def test_parse_with_dots(self):
        """DD.MM.YYYY format (points)"""
        result = parse_date_str("19.02.2025")
        assert result == date(2025, 2, 19)
        
    def test_parse_with_dashes(self):
        """DD-MM-YYYY format (tirets)"""
        result = parse_date_str("19-02-2025")
        assert result == date(2025, 2, 19)
        
    def test_parse_iso_format(self):
        """YYYY-MM-DD format (ISO)"""
        result = parse_date_str("2025-02-19")
        assert result == date(2025, 2, 19)
        
    def test_parse_iso_slash_format(self):
        """YYYY/MM/DD format"""
        result = parse_date_str("2025/02/19")
        assert result == date(2025, 2, 19)
        
    def test_parse_two_digit_year(self):
        """DD/MM/YY format (2-digit year)"""
        result = parse_date_str("19/02/25")
        assert result == date(2025, 2, 19)
        
    def test_parse_two_digit_year_1900s(self):
        """YY format dans les années 1900s"""
        result = parse_date_str("19/02/95")
        assert result == date(1995, 2, 19)
        
    def test_parse_french_month_february(self):
        """Mois en français: février"""
        result = parse_date_str("19 février 2025")
        assert result == date(2025, 2, 19)
        
    def test_parse_french_month_février_abbrev(self):
        """Mois en français abrégé: févr"""
        result = parse_date_str("19 févr 2025")
        assert result == date(2025, 2, 19)
        
    def test_parse_french_month_janvier(self):
        """Mois en français: janvier"""
        result = parse_date_str("1 janvier 2025")
        assert result == date(2025, 1, 1)
        
    def test_parse_french_month_with_dashes(self):
        """Mois français avec tirets"""
        result = parse_date_str("19-février-2025")
        assert result == date(2025, 2, 19)
        
    def test_parse_french_month_all_months(self):
        """Tester tous les mois français"""
        test_cases = [
            ("1 janvier 2025", 1),
            ("2 février 2025", 2),
            ("3 mars 2025", 3),
            ("4 avril 2025", 4),
            ("5 mai 2025", 5),
            ("6 juin 2025", 6),
            ("7 juillet 2025", 7),
            ("8 août 2025", 8),
            ("9 septembre 2025", 9),
            ("10 octobre 2025", 10),
            ("11 novembre 2025", 11),
            ("12 décembre 2025", 12),
        ]
        for date_str, month in test_cases:
            result = parse_date_str(date_str)
            assert result.month == month, f"Failed for {date_str}"
            
    def test_parse_non_breaking_space(self):
        """Test avec espace insécable"""
        result = parse_date_str("19\xa002\xa02025")
        assert result == date(2025, 2, 19)
        
    def test_parse_none(self):
        """Test avec None"""
        result = parse_date_str(None)
        assert result is None
        
    def test_parse_empty_string(self):
        """Test avec string vide"""
        result = parse_date_str("")
        assert result is None
        
    def test_parse_invalid_format(self):
        """Test avec format invalide"""
        with pytest.raises(ValueError):
            parse_date_str("invalid-date")
            
    def test_parse_invalid_day(self):
        """Test avec jour invalide"""
        with pytest.raises(ValueError):
            parse_date_str("32/02/2025")  # Jour invalide
            
    def test_parse_case_insensitive_month(self):
        """Test case-insensitive pour mois français"""
        result1 = parse_date_str("19 FÉVRIER 2025")
        result2 = parse_date_str("19 février 2025")
        assert result1 == result2 == date(2025, 2, 19)
        
    def test_parse_whitespace_trimmed(self):
        """Test avec espaces autour"""
        result = parse_date_str("  19/02/2025  ")
        assert result == date(2025, 2, 19)
        
    def test_parse_various_separators_mixed(self):
        """Test avec différents séparateurs"""
        # Tous ces formats devraient fonctionner
        test_cases = [
            ("19/02/2025", date(2025, 2, 19)),
            ("19-02-2025", date(2025, 2, 19)),
            ("19.02.2025", date(2025, 2, 19)),
            ("19 02 2025", date(2025, 2, 19)),
        ]
        for date_str, expected in test_cases:
            assert parse_date_str(date_str) == expected


class TestParseDateEdgeCases:
    """Tests des cas limites"""
    
    def test_leap_year_feb_29(self):
        """Date valide: 29 février (année bissextile)"""
        result = parse_date_str("29/02/2024")
        assert result == date(2024, 2, 29)
        
    def test_non_leap_year_feb_29(self):
        """Date invalide: 29 février (année non-bissextile)"""
        with pytest.raises(ValueError):
            parse_date_str("29/02/2025")
            
    def test_end_of_month_dates(self):
        """Derniers jours des mois"""
        test_cases = [
            ("31/01/2025", date(2025, 1, 31)),
            ("31/03/2025", date(2025, 3, 31)),
            ("30/04/2025", date(2025, 4, 30)),
        ]
        for date_str, expected in test_cases:
            assert parse_date_str(date_str) == expected


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
