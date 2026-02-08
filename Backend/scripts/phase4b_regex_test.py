#!/usr/bin/env python
"""
Phase 4B: Tester patterns regex pour détecter débits manquants
"""

import re
from decimal import Decimal

# Patterns regex à tester
REGEX_PATTERNS = [
    (r"COMMISSION\s+(\d+[.,]\d{2})", "COMMISSION"),
    (r"COMMISS\s+(\d+[.,]\d{2})", "COMMISSION (abrégé)"),
    (r"FRAIS[S]?\s+(?:DE\s+)?(?:VIREMENT|DOSSIER|COMPTE)?\s*(\d+[.,]\d{2})", "FRAIS"),
    (r"TAXE\s+(?:SUR\s+)?VALUE?\s*(\d+[.,]\d{2})", "TAXE"),
    (r"TVA\s+(\d+[.,]\d{2})", "TVA"),
    (r"RETENUE\s+(?:SUR\s+)?IMPOT\s*(\d+[.,]\d{2})", "RETENUE IMPOT"),
    (r"RETENUE\s+(\d+[.,]\d{2})", "RETENUE"),
    (r"IMPOT[S]?\s+(\d+[.,]\d{2})", "IMPOT"),
    (r"COTISATION[S]?\s+(\d+[.,]\d{2})", "COTISATION"),
    (r"INTERE?T[S]?\s+(\d+[.,]\d{2})", "INTERETS"),
    (r"CHARGE[S]?\s+(?:BANCAIRE)?\s*(\d+[.,]\d{2})", "CHARGES"),
    (r"DEBIT\s+AUTOMATIQUE\s+(\d+[.,]\d{2})", "DEBIT AUTO"),
]

def test_regex_patterns_on_ocr_text(ocr_text):
    """
    Tester tous les patterns regex sur le texte OCR
    """
    
    print("\n" + "="*80)
    print("🔍 PHASE 4B: TEST PATTERNS REGEX SUR OCR TEXT")
    print("="*80 + "\n")
    
    results = {}
    total_amount = Decimal('0')
    total_matches = 0
    
    for pattern, description in REGEX_PATTERNS:
        matches = re.findall(pattern, ocr_text, re.IGNORECASE)
        
        if matches:
            # Convertir montants
            amounts = []
            for match in matches:
                try:
                    # Gérer séparateurs (virgule ou point)
                    amount_str = match.replace(',', '.')
                    amount = Decimal(amount_str)
                    amounts.append(amount)
                except:
                    pass
            
            total_match_amount = sum(amounts)
            count = len(amounts)
            
            results[description] = {
                'count': count,
                'amount': total_match_amount,
                'matches': amounts
            }
            
            total_matches += count
            total_amount += total_match_amount
            
            print(f"✓ {description:30} → {count:3} matches, {total_match_amount:12.2f} MAD")
        else:
            print(f"✗ {description:30} → 0 matches")
    
    print(f"\n{'='*80}")
    print(f"📊 RÉSULTATS TOTAUX:")
    print(f"{'='*80}")
    print(f"   Total patterns trouvés: {total_matches} transactions")
    print(f"   Total montant détecté: {total_amount:.2f} MAD")
    print(f"   Target manquant: 1,738.61 MAD")
    print(f"   % détecté: {(total_amount / Decimal('1738.61') * 100):.1f}%\n")
    
    if total_amount >= Decimal('1500'):
        print("✅ EXCELLENT: Regex retrouve la plupart des manquants!")
    elif total_amount >= Decimal('800'):
        print("⚠️  BON: Regex retrouve ~50% des manquants, amélioration nécessaire")
    else:
        print("❌ INSUFFISANT: Regex ne retrouve pas assez, besoin de patterns supplémentaires")
    
    return results, total_amount


def suggest_additional_patterns(detected_amount, target_amount=Decimal('1738.61')):
    """
    Suggérer patterns supplémentaires basés sur manquant
    """
    
    still_missing = target_amount - detected_amount
    
    print(f"\n" + "="*80)
    print("💡 PATTERNS SUPPLÉMENTAIRES À TESTER")
    print("="*80 + "\n")
    
    print(f"Manquant restant: {still_missing:.2f} MAD\n")
    
    additional_patterns = [
        (r"(?:INTE?RES|INTERETS)\s+CREDITEUR\s+(\d+[.,]\d{2})", "INTERETS CREDITEUR"),
        (r"COMPTE\s+RENDU\s+(\d+[.,]\d{2})", "COMPTE RENDU"),
        (r"FRAIS\s+GESTION\s+(\d+[.,]\d{2})", "FRAIS GESTION"),
        (r"FRAIS\s+MAINTENANCE\s+(\d+[.,]\d{2})", "FRAIS MAINTENANCE"),
        (r"PRELEVEMENTS?\s+(\d+[.,]\d{2})", "PRELEVEMENT"),
        (r"AVIS\s+D[E']OPERATION\s+(\d+[.,]\d{2})", "AVIS OPERATION"),
        (r"ASSURANCE\s+(\d+[.,]\d{2})", "ASSURANCE"),
        (r"PENALITE\s+(\d+[.,]\d{2})", "PENALITE"),
        (r"REGUL[A]?RI[ZS]?A?TION\s+(\d+[.,]\d{2})", "REGULARISATION"),
    ]
    
    print("Patterns supplémentaires à tester:\n")
    for i, (pattern, description) in enumerate(additional_patterns, 1):
        print(f"{i:2}. {description:30} → {pattern}")
    
    print(f"\n🎯 Recommandation:")
    if still_missing > Decimal('1000'):
        print(f"   • Ajouter 5+ patterns supplémentaires")
    elif still_missing > Decimal('500'):
        print(f"   • Ajouter 3-5 patterns supplémentaires")
    else:
        print(f"   • Seulement 2-3 patterns supplémentaires")
    
    print(f"   • Puis passer à PHASE 4C (amélioration prompt)\n")


def recommendation():
    """
    Recommandations finales
    """
    
    print("="*80)
    print("📋 ÉTAPES SUIVANTES")
    print("="*80 + "\n")
    
    print("✅ PROCHAINES ACTIONS:\n")
    
    print("1️⃣ SI REGEX RETROUVE > 1,500 MAD (90%):")
    print("   → Passer directement à PHASE 4C (amélioration prompt)")
    print("   → Regex fallback suffisant pour combler les manquants\n")
    
    print("2️⃣ SI REGEX RETROUVE 800-1,500 MAD (50-90%):")
    print("   → Ajouter patterns supplémentaires")
    print("   → Re-tester jusqu'à 90%+")
    print("   → Puis PHASE 4C (amélioration prompt)\n")
    
    print("3️⃣ SI REGEX RETROUVE < 800 MAD (< 50%):")
    print("   → Ajouter beaucoup de patterns")
    print("   → Analyser PDF original pour identifier motifs manquants")
    print("   → Améliorer patterns de manière interactive")
    print("   → Puis PHASE 4C (amélioration prompt)\n")
    
    print("4️⃣ PHASE 4C: AMÉLIORATION PROMPT OPENAI:")
    print("   → Ajouter section 'CRITICAL: SMALL DEBITS'")
    print("   → Exemples explicites (montants réels)")
    print("   → Self-check pour débits < 100 MAD")
    print("   → Re-tester extraction complète\n")


if __name__ == "__main__":
    print("\n🎯 PHASE 4B: TEST PATTERNS REGEX")
    
    # Note pour l'utilisateur
    print("""
📌 UTILISATION:
    
Ce script teste les patterns regex sur le texte OCR.
Actuel pour utiliser les vraies données du PDF:
    
1. Extraire le texte OCR complet du PDF du 26/12/2025
2. Remplacer OCR_TEXT dans ce script par le vrai texte
3. Lancer le script
4. Analyser résultats
5. Si insuffisant, ajouter patterns supplémentaires
    """)
    
    # Texte OCR de démonstration (vide pour l'instant)
    OCR_TEXT_DEMO = ""
    
    # Tester patterns (sur texte vide pour l'instant)
    results, total_detected = test_regex_patterns_on_ocr_text(OCR_TEXT_DEMO)
    
    # Suggérer patterns supplémentaires
    suggest_additional_patterns(total_detected)
    
    # Recommandations
    recommendation()
    
    print("="*80)
    print("✅ PHASE 4B PRÊTE")
    print("="*80)
    print("""
PROCHAINES ÉTAPES:

1. Extraire TEXTE OCR COMPLET du PDF 26/12/2025
2. Insérer dans OCR_TEXT de ce script
3. Lancer: python Backend/scripts/phase4b_regex_test.py
4. Analyser résultats
5. Décider: patterns suffisants ou améliorer?
6. Puis PHASE 4C (prompt improvement)
    """)
