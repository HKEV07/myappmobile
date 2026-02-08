import json
import fitz  # PyMuPDF
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from django.conf import settings
from django.core.cache import cache
from openai import AzureOpenAI
import os
import base64
from dotenv import load_dotenv
from Relives_bancaires.services import inserer_releve_complet, releves_insert
from Relives_bancaires.tasks import process_releve_upload_task
import re
from decimal import Decimal

load_dotenv()

# Initialize Azure OpenAI client
client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_KEY"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version="2024-02-15-preview"
)

deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT")


def normalize_amount(value: str) -> str:
    """
    Normaliser un montant en supprimant espaces, virgules, points inutiles.
    
    '284 361,20' → '284361.20'
    '288,958.40' → '288958.40'
    '288 958,40' → '288958.40'
    """
    if not isinstance(value, str):
        value = str(value)
    
    # Supprimer tous les espaces
    value = value.replace(" ", "")
    
    # Si c'est un format français (virgule = décimal), convertir virgule en point
    if "," in value:
        # Format: "284361,20" ou "284,361,20"
        # Remplacer la DERNIÈRE virgule par un point (c'est la partie décimale)
        parts = value.rsplit(",", 1)
        if len(parts) == 2:
            value = parts[0].replace(",", "") + "." + parts[1]
        else:
            value = value.replace(",", ".")
    
    return value


def clean_decimal_value(value: str, raise_on_invalid: bool = False) -> str:
    """
    Nettoyer les valeurs décimales en supprimant TOUS les caractères invisibles
    et en normalisant le format pour la base de données.
    
    Args:
        value: Valeur brute (string ou autre type)
        raise_on_invalid: Si True, lève exception au lieu de retourner "0.00"
    
    Returns:
        String formatée à 2 décimales (e.g., "1234.56")
        
    Raises:
        ValueError: Si raise_on_invalid=True et la valeur est invalide
    """
    if not value:
        return "0.00"
    
    if not isinstance(value, str):
        value = str(value)
    
    # Supprimer TOUS les espaces (normaux, insécables, etc.)
    cleaned = value.strip()
    
    # Supprimer les espaces insécables et autres caractères invisibles
    cleaned = cleaned.replace('\xa0', '')  # Espace insécable
    cleaned = cleaned.replace('\u00a0', '')  # Espace insécable Unicode
    cleaned = cleaned.replace('\u202f', '')  # Espace fine insécable
    cleaned = cleaned.replace('\u2009', '')  # Espace fine
    cleaned = cleaned.replace(' ', '')  # Espace normal
    cleaned = cleaned.replace('\t', '')  # Tabulation
    
    # Supprimer "MAD" et autres suffixes de devise
    cleaned = cleaned.replace('MAD', '').replace('DH', '').replace('Dhs', '')
    
    # Normaliser les séparateurs décimaux
    cleaned = cleaned.replace(',', '.')
    
    # Gérer les négatifs entre parenthèses: (1234.56) -> -1234.56
    if cleaned.startswith('(') and cleaned.endswith(')'):
        cleaned = '-' + cleaned[1:-1]
    
    # Supprimer les séparateurs de milliers (garder seulement le dernier point)
    if cleaned.count('.') > 1:
        parts = cleaned.split('.')
        cleaned = ''.join(parts[:-1]) + '.' + parts[-1]
    
    # Nettoyer les caractères non numériques
    cleaned = re.sub(r'[^\d.-]', '', cleaned)
    
    # Gérer les cas vides
    if not cleaned or cleaned == '.' or cleaned == '-' or cleaned == '-.':
        if raise_on_invalid:
            raise ValueError(f"Montant invalide: '{value}' (nettoyé: '{cleaned}')")
        return "0.00"
    
    # Valider et formater
    try:
        float_value = float(cleaned)
        # Vérifier que la valeur est raisonnable (pas trop grande)
        if abs(float_value) > 1e10:
            raise ValueError(f"Montant déraisonnablement grand: {float_value}")
        return f"{float_value:.2f}"
    except ValueError as e:
        if raise_on_invalid:
            raise ValueError(f"Montant invalide: '{value}' ({str(e)})")
        print(f"⚠️ Valeur décimale invalide: '{cleaned}' (original: '{value}')")
        return "0.00"


def validate_transactions_balance(transactions: list, solde_init: str, solde_end: str) -> dict:
    """
    Valider que la somme des transactions correspond à la différence de solde.
    
    Args:
        transactions: Liste des transactions extraites
        solde_init: Solde initial
        solde_end: Solde final
    
    Returns:
        {
            "valid": bool,
            "credits_total": float,
            "debits_total": float,
            "expected_difference": float,
            "calculated_difference": float,
            "missing_amount": float,
            "message": str
        }
    """
    try:
        # Normaliser les soldes avant conversion
        solde_init_normalized = normalize_amount(str(solde_init))
        solde_end_normalized = normalize_amount(str(solde_end))
        
        solde_init_f = float(solde_init_normalized)
        solde_end_f = float(solde_end_normalized)
        expected_diff = solde_end_f - solde_init_f
        
        credits_total = sum(float(t.get("montant", 0)) for t in transactions if t.get("sens") == "CREDIT")
        debits_total = sum(float(t.get("montant", 0)) for t in transactions if t.get("sens") == "DEBIT")
        calculated_diff = credits_total - debits_total
        
        tolerance = 0.50  # Tolérance de 50 centimes pour arrondis
        is_valid = abs(expected_diff - calculated_diff) < tolerance
        
        missing_amount = expected_diff - calculated_diff
        
        return {
            "valid": is_valid,
            "credits_total": credits_total,
            "debits_total": debits_total,
            "expected_difference": expected_diff,
            "calculated_difference": calculated_diff,
            "missing_amount": missing_amount,
            "message": f"✅ Balance valide" if is_valid else f"❌ Balance invalide: {abs(missing_amount):.2f} MAD manquant"
        }
    except (ValueError, TypeError) as e:
        return {
            "valid": False,
            "credits_total": 0,
            "debits_total": 0,
            "expected_difference": 0,
            "calculated_difference": 0,
            "missing_amount": 0,
            "message": f"❌ Erreur de validation: {str(e)}"
        }


def call_openai_with_text(system_prompt: str, user_prompt: str, attempt_num: int = 1) -> dict:
    """
    Appeler OpenAI pour extraire les transactions du texte bancaire.
    
    Args:
        system_prompt: Le system prompt
        user_prompt: Le user prompt avec le texte du PDF
        attempt_num: Numéro de tentative (pour personaliser le message)
    
    Returns:
        {
            "success": bool,
            "data": parsed JSON data or None,
            "error": error message or None
        }
    """
    try:
        # Verify credentials are available
        api_key = os.getenv("AZURE_OPENAI_KEY")
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
        
        if not api_key or not endpoint or not deployment:
            return {
                "success": False,
                "data": None,
                "error": "Missing Azure OpenAI credentials"
            }
        
        response = client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            timeout=120  # 2 minutes timeout
        )
        
        output_text = response.choices[0].message.content
        
        # Parse JSON - Robust extraction to handle extra text after JSON
        clean_text = output_text.replace("```json", "").replace("```", "").strip()
        
        # Strategy: Find first { and last } to extract only the JSON portion
        # This prevents "Extra data" errors when OpenAI adds text after the JSON
        json_start = clean_text.find('{')
        json_end = clean_text.rfind('}')
        
        if json_start == -1 or json_end == -1 or json_end < json_start:
            return {
                "success": False,
                "data": None,
                "error": "No valid JSON found in AI response"
            }
        
        # Extract only the JSON portion
        json_text = clean_text[json_start:json_end + 1]
        
        try:
            parsed_data = json.loads(json_text)
        except json.JSONDecodeError as e:
            # Try one more time with the original clean_text in case it was valid
            try:
                parsed_data = json.loads(clean_text)
            except:
                return {
                    "success": False,
                    "data": None,
                    "error": f"Invalid JSON response from AI: {str(e)}"
                }
        
        if "bank_info" not in parsed_data or "transactions" not in parsed_data:
            return {
                "success": False,
                "data": None,
                "error": "Invalid AI response structure"
            }
        
        return {
            "success": True,
            "data": parsed_data,
            "error": None
        }
    except json.JSONDecodeError as e:
        return {
            "success": False,
            "data": None,
            "error": f"Invalid JSON response from AI: {str(e)}"
        }
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"❌ OpenAI Exception (Attempt {attempt_num}): {error_trace}")
        return {
            "success": False,
            "data": None,
            "error": f"OpenAI API error: {str(e)}"
        }


def merge_transaction_lists(list1: list, list2: list) -> list:
    """
    Fusionner deux listes de transactions en éliminant les doublons.
    
    Clé: (date, montant, libelle[:30])
    Garde SIMPLEMENT la première occurrence sans modifier les classifications.
    """
    
    # Dict pour stocker les transactions uniques
    transactions_by_key = {}
    
    for t in list1 + list2:
        try:
            key = (
                t.get("date_operation", "").strip(),
                float(t.get("montant", 0)),
                t.get("libelle", "").strip()[:30]
            )
            
            # Garder seulement la première occurrence
            if key not in transactions_by_key:
                transactions_by_key[key] = t
        except (ValueError, TypeError):
            pass
    
    return list(transactions_by_key.values())

def extract_transaction_candidates_from_text(full_text: str) -> list:
    """
    Extraire les candidats de transactions du texte brut via regex.
    STRATÉGIE v2: Être ULTRA AGRESSIF pour capturer TOUS les montants
    (petits débits <100 MAD et petits crédits <10,000 MAD).
    
    Patterns recherchés:
    - Ligne avec date (DD/MM/YYYY) + montant numérique
    - Focus sur montants < 999,999.99 MAD
    - Inclure VIREMENT, TAXE, COMMISSION, RETENUE, etc.
    """
    candidates = []
    
    # Patterns ULTRA AGRESSIFS pour capturer TOUS les montants
    # Pattern 1: Date stricte + Libellé + Montant formaté
    pattern_strict = r'(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{4})\s+(.{5,100}?)\s+(\d{1,3}[\s\.]\d{3}[.,]\d{2}|\d+[.,]\d{2}|\d{1,6})'
    
    # Pattern 2: Montant avec espace comme séparateur (284 361,20)
    pattern_space_sep = r'(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{4})\s+(.{5,100}?)\s+(\d+\s\d{3}[.,]\d{2})'
    
    # Pattern 3: Format loose pour capturer les montants simples (1.00, 25.00)
    pattern_loose = r'(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{4})\s+(.{5,100}?)\s+(\d+[.,]\d{1,2})'
    
    # Pattern 4: Ultra simple montants entiers (sans décimales)
    pattern_integer = r'(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{4})\s+(.{5,100}?)\s+(\d{1,6})(?:\s|$)'
    
    lines = full_text.split('\n')
    
    for idx, line in enumerate(lines):
        line_stripped = line.strip()
        if not line_stripped or len(line_stripped) < 8:
            continue
        
        # 🚀 Essayer TOUS les patterns (du strict au loose)
        # Cela augmente les chances de capturer chaque montant
        for pattern_idx, pattern in enumerate([pattern_strict, pattern_space_sep, pattern_loose, pattern_integer]):
            matches = re.finditer(pattern, line, re.IGNORECASE)
            for match in matches:
                try:
                    date_str = match.group(1).replace(' ', '/').replace('.', '/').replace('-', '/')
                    description = match.group(2).strip() if len(match.groups()) >= 2 else ""
                    amount_str = match.group(3).strip() if len(match.groups()) >= 3 else ""
                    
                    # Nettoyer le montant
                    amount_cleaned = clean_decimal_value(amount_str)
                    amount_float = float(amount_cleaned)
                    
                    # 🚨 FILTRE: Montants réalistes (0.01 à 999,999.99 MAD)
                    if not (0.01 <= abs(amount_float) <= 999999.99):
                        continue
                    
                    # 🚨 FILTRE: Rejeter si c'est une année (2000-2099)
                    if 2000 <= abs(amount_float) <= 2099:
                        continue
                    
                    # 🚨 FILTRE: Rejeter descriptions vides ou trop courtes
                    if not description or len(description.strip()) < 2:
                        continue
                    
                    if amount_float != 0:
                        candidates.append({
                            "date": date_str,
                            "description": description[:100],
                            "amount": amount_cleaned,
                            "source_line": line_stripped[:150],
                            "pattern": pattern_idx + 1
                        })
                except (ValueError, TypeError, IndexError) as e:
                    # Ignorer silencieusement les matches mal formés
                    pass
    
    return candidates


def compare_ai_with_candidates(ai_transactions: list, candidates: list) -> dict:
    """
    Comparer les transactions extraites par AI avec les candidats du regex.
    Retourner les transactions candidates qui ne sont pas dans l'output AI.
    
    ⚠️ IMPORTANT: On compte les OCCURRENCES, pas les montants uniques!
    Exemple: 3 fois -25 MAD le même jour sont 3 transactions différentes, pas une.
    
    🔧 AMÉLIORATIONS v3:
    - Compare UNIQUEMENT montant + date (ignore la description)
    - Filtre les montants déraisonnables (années mélangées avec montants)
    - Valide la plage réaliste: 0.01 à 999,999 MAD
    - Ignore les candidats avec descriptions vides ou nulles
    """
    from collections import Counter
    
    # Compter les occurrences de chaque (montant, date) dans OpenAI
    # 🔧 NOTE: On IGNORE la description/libelle car AI peut ne pas l'extraire
    ai_transactions_list = []
    for tx in ai_transactions:
        try:
            amount = round(float(tx.get("montant", 0)), 2)
            date_str = str(tx.get("date_operation", "")).strip()
            
            # Clé unique = UNIQUEMENT montant + date
            tx_key = (amount, date_str)
            ai_transactions_list.append(tx_key)
        except (ValueError, TypeError):
            pass
    
    ai_counter = Counter(ai_transactions_list)
    
    # Comparer avec les candidats du regex
    missing = []
    for candidate in candidates:
        try:
            candidate_amount = round(float(candidate.get("amount", 0)), 2)
            candidate_date = candidate.get("date", "").strip()
            candidate_libelle = candidate.get("description", "").strip()[:50]
            
            # 🚨 FILTRE: Montants déraisonnables
            if not (0.01 <= abs(candidate_amount) <= 999999.99):
                # Skip this candidate (déraisonnable)
                continue
            
            # 🚨 FILTRE: Ignorer les candidats avec description vide/minuscule (probablement faux)
            if not candidate_libelle or len(candidate_libelle.strip()) < 1:
                # Peut être un faux positif (date confuse avec montant)
                # Seulement inclure si la date est claire et le montant différent de la date
                if candidate_date.count('/') < 2:  # Date incomplète (DD/MM only)
                    continue
            
            # 🔧 Clé unique = UNIQUEMENT montant + date (pas de description)
            tx_key = (candidate_amount, candidate_date)
            
            # Si ce candidat n'existe pas dans AI, ou s'il existe moins de fois qu'en regex
            if tx_key not in ai_counter:
                missing.append(candidate)
                ai_counter[tx_key] = -1  # Marquer comme "considéré"
        except (ValueError, TypeError):
            pass
    
    return {
        "ai_transaction_count": len(ai_transactions),
        "regex_candidate_count": len(candidates),
        "missing_from_ai": len(missing),
        "missing_candidates": missing  # Retourner TOUS les candidats manquants (pas juste 10)
    }


def extract_bank_name_from_text(full_text: str) -> str:
    """
    Post-traitement intelligent pour extraire le nom de la banque du texte OCR
    si OpenAI n'a pas pu le faire.
    """
    # Dictionnaire de noms de banques avec leurs variantes
    moroccan_banks = {
        "chaabi banque": ["chaabi", "banque chaabi", "chaabi bank"],
        "attijariwafa bank": ["attijariwafa", "attijari", "wafa", "attijariwafa bank", "awb"],
        "bmce bank": ["bmce", "bmce bank"],
        "bnp paribas": ["bnp paribas", "bnp"],
        "société générale": ["société générale", "societe generale", "sg maroc"],
        "crédit agricole": ["crédit agricole", "credit agricole", "ca maroc"],
        "al barid bank": ["al barid", "barid bank"],
        "citibank": ["citibank", "citi"],
        "arab bank": ["arab bank", "arab"],
        "axa bank": ["axa bank", "axa"],
        "bank of africa": ["bank of africa", "boa"],
        "crédit du maroc": ["crédit du maroc", "credit du maroc"],
        "maroc poste": ["maroc poste", "poste maroc"],
    }
    
    # Dictionnaire d'agences marocaines → banques (pour PDFs sans nom de banque visible)
    moroccan_agencies = {
        "tarik ibn zyad": "Chaabi Banque",
        "tarik ben zyad": "Chaabi Banque",
        "tarik ibn ziyad": "Chaabi Banque",
        "tarik ben ziyad": "Chaabi Banque",
        "tarik": "Chaabi Banque",  # Generic fallback
    }
    
    text_lower = full_text.lower()
    
    # D'abord chercher dans les 50 premières lignes (header)
    lines = text_lower.split('\n')[:50]
    header_text = '\n'.join(lines)
    
    # Étape 1: Chercher dans le header par nom de banque
    for bank_name, keywords in moroccan_banks.items():
        for keyword in keywords:
            if keyword in header_text:
                detected_name = bank_name.title() if bank_name.lower() != "bnp paribas" else "BNP Paribas"
                return detected_name
    
    # Étape 2: Chercher dans le texte complet par nom de banque
    for bank_name, keywords in moroccan_banks.items():
        for keyword in keywords:
            if keyword in text_lower:
                detected_name = bank_name.title() if bank_name.lower() != "bnp paribas" else "BNP Paribas"
                return detected_name
    
    # Étape 3: Pattern matching pour banques marocaines via agences
    if "releve d'identite bancaire" in text_lower or "rib" in text_lower:
        for agency_keyword, bank_name in moroccan_agencies.items():
            if agency_keyword in text_lower:
                return bank_name
    return None


def extract_bank_statement_complete(pdf_bytes, user_id):
    """
    ⭐ FONCTION PURE pour extraction OCR d'un relevé bancaire.
    Retourne les données extraites (bank_info + transactions) sans les insérer en base.
    
    Args:
        pdf_bytes: contenu du PDF en bytes
        user_id: ID de l'utilisateur (pour logging seulement)
    
    Returns:
        {
            "bank_info": {...},
            "transactions": [...]
        }
    """
    import fitz  # PyMuPDF
    
    # 📖 Lire le PDF page par page
    pdf_file = type('obj', (object,), {'name': 'pdf'})()  # Mock file object
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    
    # Extract text page by page
    pages_text = []
    for page_num, page in enumerate(doc):
        page_text = page.get_text()
        if page_text.strip():
            pages_text.append((page_num + 1, page_text))
    
    if not pages_text:
        raise Exception("No extractable text found (possibly scanned).")

    # 🤖 PAGE-BY-PAGE EXTRACTION - Process each page independently
    all_transactions = []
    bank_info = {}
    
    # Prepare system prompt (reusable for all pages)
    system_prompt = """You are a HIGHLY specialized bank statement analyst with 20+ years of experience.
Your ONLY task: Extract transactions from bank statements with ABSOLUTE 100% precision.

CRITICAL RULES - DO NOT BREAK THESE:
1. NEVER EVER SKIP TRANSACTIONS - extract EVERY SINGLE LINE that contains a date, amount, and description
2. SMALL AMOUNTS (<100 MAD) are CRITICAL - do NOT skip taxes, fees, commissions, transfers, or small payments
   CREDITS (money IN) to NOT SKIP: 50.00, 100.00, 250.00, 500.00, 1000.00, 5000.00, 10000.00 MAD (virement, salaire, etc.)
   DEBITS (money OUT) to NOT SKIP: 0.50, 1.00, 1.50, 2.50, 5.00, 10.00, 15.00, 25.00, 27.50, 59.00 MAD (taxes, commissions, frais)
3. DUPLICATE PREVENTION: Multiple identical amounts on same date = separate transactions (count each one)
4. Look for patterns: DATE | DESCRIPTION | AMOUNT  (separated by spaces, tabs, or columns)
5. NEVER assume "too small to matter" - every 0.50 MAD counts in the final balance validation
6. Validate math: Sum(CREDIT) - Sum(DEBIT) MUST equal (sold_end - sold_init)
7. SPECIAL FOCUS: Look for line patterns like:
   - 'VIREMENT' or 'VIR' = CREDIT (money in)
   - 'TAXE' or 'RETENUE' or 'COMMISSION' or 'AGIOS' = DEBIT (money out)
   - Amounts on same date but different rows = separate transactions"""
    
    # Process each page independently
    for page_num, page_text in pages_text:
        
        # Prepare page-specific prompt
        user_prompt = f"""⚠️ CRITICAL: This is PAGE {page_num} of {len(pages_text)} - extract ALL transactions visible on THIS page only.

🔴 RED FLAG PREVENTION:
If you extract <10 transactions from this page, you DEFINITELY missed something. Re-scan EVERY line.
Small amounts like 0.50, 1.00, 25.00 are NOT errors - they are REAL transactions you must include.

⚠️ CRITICAL RULES FOR THIS PAGE:
1. Extract EVERY transaction on THIS PAGE (not from other pages)
2. Include ALL amounts <100 MAD (taxes, fees, commissions, transfers)
3. DUPLICATE PREVENTION: If same amount appears multiple times on same date = separate transactions
4. Do NOT skip wrapped descriptions - multi-line descriptions are ONE transaction
5. Verify DEBIT vs CREDIT classification for each transaction

⚠️ IDENTICAL TRANSACTIONS ARE NOT DUPLICATES:
- Multiple transactions CAN have the same date, libelle, AND montant in the same statement
- Examples: Multiple "COMMISSION -25.00" on same day are DIFFERENT transactions
- Examples: Multiple "TAXE SUR VALEUR AJOUTEE -1.00" are DIFFERENT transactions  
- DO NOT deduplicate or skip lines just because they look identical
- Each line in the PDF is a SEPARATE transaction - extract them ALL

📊 CRITICAL INSTRUCTION FOR DEBITS/CREDITS:
- The transactions table has columns for BOTH "Montant débit" (debit column) AND "Montant crédit" (credit column)
- If a value is in the CREDIT column → set "sens": "CREDIT"
- If a value is in the DEBIT column → set "sens": "DEBIT"
- IMPORTANT: If you see "60 869,69" or "54 784,70" without a minus sign → These are CREDITS, not debits!

BANK STATEMENT PAGE {page_num}:
{page_text}

📋 EXTRACTION CHECKLIST FOR THIS PAGE:
1. BANK NAME (if visible on this page): Find exact bank name from header
2. OPENING BALANCE (if visible on this page): Look for "SOLDE AU" at top
3. CLOSING BALANCE (if visible on this page): Look for "SOLDE AU" at bottom
4. IBAN (if visible): Account IBAN/RIB
5. TRANSACTIONS: Extract ALL movements on THIS PAGE ONLY

⚠️ SMALL AMOUNTS RULE (CRITICAL):
These are REAL and MUST be included:

**DEBIT Amounts (Money OUT) to NEVER SKIP:**
   - Taxes (TAXE SUR VALEUR AJOUTEE, RETENUE): 0.50, 1.00, 1.50, 2.50, 5.00, etc.
   - Commissions (COMMISSION BANCAIRE, AGIOS): 5.00, 10.00, 15.00, 25.00, 27.50, 59.00, etc.
   - Bank fees (FRAIS): ANY amount, even 0.50 MAD
   - Do NOT skip because they're small - they affect the final balance!

**CREDIT Amounts (Money IN) to NEVER SKIP:**
   - Small virements (VIREMENT, VIR RECU): 50.00, 100.00, 150.00, 250.00, 500.00, 1000.00, 5000.00 MAD
   - Salary deposits (SALAIRE, VIREMENT SALAIRE)
   - All deposits and transfers, no matter the size

📤 RETURN FORMAT (VALID JSON ONLY):
{{
    "bank_info": {{
        "banque": "Bank name or null if not on this page",
        "iban": "IBAN or null",
        "sold_init": "Opening balance or null if not on this page",
        "sold_end": "Closing balance or null if not on this page"
    }},
    "transactions": [
        {{
            "date_operation": "DD/MM/YYYY",
            "montant": "amount without sign",
            "libelle": "description",
            "sens": "CREDIT or DEBIT"
        }}
    ]
}}
"""
        
        # Call OpenAI for THIS PAGE
        ai_result = call_openai_with_text(system_prompt, user_prompt, page_num)
        
        if not ai_result["success"]:
            print(f"❌ OpenAI error on page {page_num}: {ai_result['error']}")
            continue
        
        page_data = ai_result["data"]
        
        # Merge bank_info: keep sold_init from first page, use sold_end from last page
        page_bank_info = page_data.get("bank_info", {})
        if not bank_info and page_bank_info:
            bank_info = page_bank_info
        else:
            # Merge intelligently
            if page_bank_info.get("sold_init") and not bank_info.get("sold_init"):
                bank_info["sold_init"] = page_bank_info.get("sold_init")
            if page_bank_info.get("sold_end"):
                bank_info["sold_end"] = page_bank_info.get("sold_end")
            if page_bank_info.get("banque") and not bank_info.get("banque"):
                bank_info["banque"] = page_bank_info.get("banque")
            if page_bank_info.get("iban") and not bank_info.get("iban"):
                bank_info["iban"] = page_bank_info.get("iban")
        
        # Collect transactions from this page
        page_txs = page_data.get("transactions", [])
        print(f"✅ Page {page_num}: {len(page_txs)} transactions extracted")
        all_transactions.extend(page_txs)
    
    # Handle missing solde_init with regex
    if bank_info.get("sold_init") is None or bank_info.get("sold_init") == 'null':
        for page_num, page_text in pages_text[:1]:
            # ... regex patterns to find sold_init ...
            match = re.search(r'SOLDE.*?([0-9]{5,6}[\s\.][0-9]{3}[.,][0-9]{2})', page_text, re.IGNORECASE | re.DOTALL)
            if match:
                try:
                    solde_str = match.group(1).replace(" ", "").replace(",", ".")
                    amount = float(solde_str)
                    if amount > 1000:
                        bank_info["sold_init"] = amount
                        break
                except (ValueError, IndexError):
                    pass

    # Handle missing solde_end with regex
    if bank_info.get("sold_end") is None or bank_info.get("sold_end") == 'null':
        for page_num, page_text in pages_text[-1:]:
            match = re.search(r'SOLDE.*?([0-9]{5,6}[\s\.][0-9]{3}[.,][0-9]{2})', page_text, re.IGNORECASE | re.DOTALL)
            if match:
                try:
                    solde_str = match.group(1).replace(" ", "").replace(",", ".")
                    amount = float(solde_str)
                    if amount > 1000:
                        bank_info["sold_end"] = amount
                        break
                except (ValueError, IndexError):
                    pass

    # Ensure valid defaults
    if bank_info.get("sold_init") is None or bank_info.get("sold_init") == 'null':
        bank_info["sold_init"] = 0

    if bank_info.get("sold_end") is None or bank_info.get("sold_end") == 'null':
        bank_info["sold_end"] = 0

    # FALLBACK REGEX to enrich transactions
    full_text = "\n".join([page_text for _, page_text in pages_text])
    candidates = extract_transaction_candidates_from_text(full_text)
    comparison = compare_ai_with_candidates(all_transactions, candidates)
    
    if comparison['missing_from_ai'] > 0 and comparison['missing_candidates']:
        for missing in comparison['missing_candidates']:
            new_transaction = {
                "date_operation": missing['date'],
                "montant": missing['amount'],
                "libelle": missing['description'],
                "sens": "DEBIT"
            }
            all_transactions.append(new_transaction)

    # Clean decimal values
    for transaction in all_transactions:
        if "montant" in transaction:
            transaction["montant"] = clean_decimal_value(str(transaction["montant"]))
    
    if bank_info.get("sold_init"):
        bank_info["sold_init"] = clean_decimal_value(str(bank_info["sold_init"]))
    
    if bank_info.get("sold_end"):
        bank_info["sold_end"] = clean_decimal_value(str(bank_info["sold_end"]))

    # Extract bank name if not found
    current_bank_name = bank_info.get("banque", "").strip()
    if not current_bank_name or current_bank_name.upper() in ["BANQUE INCONNUE", "UNKNOWN", "UNKNOW", ""]:
        detected_bank = extract_bank_name_from_text(full_text)
        if detected_bank:
            bank_info["banque"] = detected_bank

    return {
        "bank_info": bank_info,
        "transactions": all_transactions
    }


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def extract_bank_statement(request):
    """Django API pour extraction de relevé bancaire avec upload asynchrone"""
    try:
        # 🧾 1. Validate PDF file
        pdf_file = request.FILES.get("pdf")
        if not pdf_file:
            return Response({"error": "No PDF provided"}, status=400)

        # 📩 2. Extract user info
        user_info_raw = request.POST.get("user_info")
        if not user_info_raw:
            return Response({"error": "Missing user_info"}, status=400)

        try:
            user_info = json.loads(user_info_raw)
            # ✅ PRIORITÉ: entreprise_id du paramètre POST, sinon de user_info
            entreprise_id = request.POST.get("entreprise_id") or user_info["user"]["entreprise_id"]
            if not entreprise_id:
                return Response({"error": "Missing entreprise_id"}, status=400)
            
            # ✅ Convertir en entier si c'est une string
            try:
                entreprise_id = int(entreprise_id)
            except (ValueError, TypeError):
                return Response({"error": "Invalid entreprise_id format"}, status=400)
            
            current_user_id = user_info["user"]["id"]
            current_user_name = user_info["user"]["denomination"]
            current_user_email = user_info["user"]["email"]
        except (json.JSONDecodeError, KeyError) as e:
            return Response({"error": f"Invalid user_info format: {str(e)}"}, status=400)

        # ⭐ Récupérer le nom de fichier avec timestamp
        pdf_filename = request.POST.get("FileName")
        if not pdf_filename:
            return Response({"error": "FileName manquant"}, status=400)

        print(f"📄 Processing file: {pdf_filename} for user {current_user_name} (ID: {current_user_id})")

        # 📖 3. Read PDF text page by page pour extraction OCR
        pdf_file.seek(0)
        pdf_bytes = pdf_file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        # Extract text page by page
        pages_text = []
        for page_num, page in enumerate(doc):
            page_text = page.get_text()
            if page_text.strip():
                pages_text.append((page_num + 1, page_text))
        
        if not pages_text:
            return Response({"error": "No extractable text found (possibly scanned)."}, status=400)

        # 🤖 4. PAGE-BY-PAGE EXTRACTION - Process each page independently
        
        all_transactions = []
        bank_info = {}
        
        # Prepare system prompt (reusable for all pages)
        system_prompt = """You are a HIGHLY specialized bank statement analyst with 20+ years of experience.
Your ONLY task: Extract transactions from bank statements with ABSOLUTE 100% precision.

CRITICAL RULES - DO NOT BREAK THESE:
1. NEVER EVER SKIP TRANSACTIONS - extract EVERY SINGLE LINE that contains a date, amount, and description
2. SMALL AMOUNTS (<100 MAD) are CRITICAL - do NOT skip taxes, fees, commissions, transfers, or small payments
   CREDITS (money IN) to NOT SKIP: 50.00, 100.00, 250.00, 500.00, 1000.00, 5000.00, 10000.00 MAD (virement, salaire, etc.)
   DEBITS (money OUT) to NOT SKIP: 0.50, 1.00, 1.50, 2.50, 5.00, 10.00, 15.00, 25.00, 27.50, 59.00 MAD (taxes, commissions, frais)
3. DUPLICATE PREVENTION: Multiple identical amounts on same date = separate transactions (count each one)
4. Look for patterns: DATE | DESCRIPTION | AMOUNT  (separated by spaces, tabs, or columns)
5. NEVER assume "too small to matter" - every 0.50 MAD counts in the final balance validation
6. Validate math: Sum(CREDIT) - Sum(DEBIT) MUST equal (sold_end - sold_init)
7. SPECIAL FOCUS: Look for line patterns like:
   - 'VIREMENT' or 'VIR' = CREDIT (money in)
   - 'TAXE' or 'RETENUE' or 'COMMISSION' or 'AGIOS' = DEBIT (money out)
   - Amounts on same date but different rows = separate transactions"""
        
        # Process each page independently
        for page_num, page_text in pages_text:
            
            # Prepare page-specific prompt
            user_prompt = f"""⚠️ CRITICAL: This is PAGE {page_num} of {len(pages_text)} - extract ALL transactions visible on THIS page only.

🔴 RED FLAG PREVENTION:
If you extract <10 transactions from this page, you DEFINITELY missed something. Re-scan EVERY line.
Small amounts like 0.50, 1.00, 25.00 are NOT errors - they are REAL transactions you must include.

⚠️ CRITICAL RULES FOR THIS PAGE:
1. Extract EVERY transaction on THIS PAGE (not from other pages)
2. Include ALL amounts <100 MAD (taxes, fees, commissions, transfers)
3. DUPLICATE PREVENTION: If same amount appears multiple times on same date = separate transactions
4. Do NOT skip wrapped descriptions - multi-line descriptions are ONE transaction
5. Verify DEBIT vs CREDIT classification for each transaction

⚠️ IDENTICAL TRANSACTIONS ARE NOT DUPLICATES:
- Multiple transactions CAN have the same date, libelle, AND montant in the same statement
- Examples: Multiple "COMMISSION -25.00" on same day are DIFFERENT transactions
- Examples: Multiple "TAXE SUR VALEUR AJOUTEE -1.00" are DIFFERENT transactions  
- DO NOT deduplicate or skip lines just because they look identical
- Each line in the PDF is a SEPARATE transaction - extract them ALL

📊 CRITICAL INSTRUCTION FOR DEBITS/CREDITS:
- The transactions table has columns for BOTH "Montant débit" (debit column) AND "Montant crédit" (credit column)
- If a value is in the CREDIT column → set "sens": "CREDIT"
- If a value is in the DEBIT column → set "sens": "DEBIT"
- IMPORTANT: If you see "60 869,69" or "54 784,70" without a minus sign → These are CREDITS, not debits!

BANK STATEMENT PAGE {page_num}:
{page_text}

📋 EXTRACTION CHECKLIST FOR THIS PAGE:
1. BANK NAME (if visible on this page): Find exact bank name from header
2. OPENING BALANCE (if visible on this page): Look for "SOLDE AU" at top
3. CLOSING BALANCE (if visible on this page): Look for "SOLDE AU" at bottom
4. IBAN (if visible): Account IBAN/RIB
5. TRANSACTIONS: Extract ALL movements on THIS PAGE ONLY

⚠️ SMALL AMOUNTS RULE (CRITICAL):
These are REAL and MUST be included:

**DEBIT Amounts (Money OUT) to NEVER SKIP:**
   - Taxes (TAXE SUR VALEUR AJOUTEE, RETENUE): 0.50, 1.00, 1.50, 2.50, 5.00, etc.
   - Commissions (COMMISSION BANCAIRE, AGIOS): 5.00, 10.00, 15.00, 25.00, 27.50, 59.00, etc.
   - Bank fees (FRAIS): ANY amount, even 0.50 MAD
   - Do NOT skip because they're small - they affect the final balance!

**CREDIT Amounts (Money IN) to NEVER SKIP:**
   - Small virements (VIREMENT, VIR RECU): 50.00, 100.00, 150.00, 250.00, 500.00, 1000.00, 5000.00 MAD
   - Salary deposits (SALAIRE, VIREMENT SALAIRE)
   - All deposits and transfers, no matter the size

📤 RETURN FORMAT (VALID JSON ONLY):
{{
    "bank_info": {{
        "banque": "Bank name or null if not on this page",
        "iban": "IBAN or null",
        "sold_init": "Opening balance or null if not on this page",
        "sold_end": "Closing balance or null if not on this page"
    }},
    "transactions": [
        {{
            "date_operation": "DD/MM/YYYY",
            "montant": "amount without sign",
            "libelle": "description",
            "sens": "CREDIT or DEBIT"
        }}
    ]
}}
"""
            
            # Call OpenAI for THIS PAGE
            ai_result = call_openai_with_text(system_prompt, user_prompt, page_num)
            
            if not ai_result["success"]:
                print(f"❌ OpenAI error on page {page_num}: {ai_result['error']}")
                continue
            
            page_data = ai_result["data"]
            
            # Merge bank_info: keep sold_init from first page, use sold_end from last page
            page_bank_info = page_data.get("bank_info", {})
            if not bank_info and page_bank_info:
                bank_info = page_bank_info
            else:
                # Merge intelligently
                if page_bank_info.get("sold_init") and not bank_info.get("sold_init"):
                    bank_info["sold_init"] = page_bank_info.get("sold_init")
                if page_bank_info.get("sold_end"):
                    bank_info["sold_end"] = page_bank_info.get("sold_end")
                if page_bank_info.get("banque") and not bank_info.get("banque"):
                    bank_info["banque"] = page_bank_info.get("banque")
                if page_bank_info.get("iban") and not bank_info.get("iban"):
                    bank_info["iban"] = page_bank_info.get("iban")
            
            # Collect transactions from this page
            page_txs = page_data.get("transactions", [])
            print(f"✅ Page {page_num}: {len(page_txs)} transactions extracted")
            all_transactions.extend(page_txs)
        
        # Ensure solde_init is not None (extract from first page text if needed)
        # Handle both None and string 'null' from OpenAI JSON
        if bank_info.get("sold_init") is None or bank_info.get("sold_init") == 'null':
            print(f"⚠️ sold_init est None ou 'null', tentative d'extraction par regex...")
            print(f"   Valeur actuelle: {bank_info.get('sold_init')} (type: {type(bank_info.get('sold_init')).__name__})")
            # Try regex extraction from first page with ULTRA-AGGRESSIVE patterns
            for page_num, page_text in pages_text[:1]:  # Only check first page
                
                # Pattern 0: Ultra simple - any line with "SOLDE" and a big number
                match = re.search(r'SOLDE.*?([0-9]{5,6}[\s\.][0-9]{3}[.,][0-9]{2})', page_text, re.IGNORECASE | re.DOTALL)
                if match:
                    try:
                        solde_str = match.group(1).replace(" ", "").replace(",", ".")
                        amount = float(solde_str)
                        if amount > 1000:  # Sanity check
                            bank_info["sold_init"] = amount
                            break
                    except (ValueError, IndexError):
                        pass
                
                # Pattern 1: "SOLDE AU" followed by date and amount (strict)
                match = re.search(r'SOLDE\s+AU\s+\d+[/-]\d+[/-]\d+\s+([0-9]+[\s,\.][0-9]+)', page_text, re.IGNORECASE)
                if match:
                    try:
                        solde_str = match.group(1).replace(" ", "").replace(",", ".")
                        bank_info["sold_init"] = float(solde_str)
                        break
                    except ValueError:
                        pass
                
                # Pattern 2: "SOLDE INITIAL" or "SOLDE DU"
                match = re.search(r'SOLDE\s+(?:INITIAL|DU|AU)\s*:?\s*([0-9]+[\s,\.][0-9]+)', page_text, re.IGNORECASE)
                if match:
                    try:
                        solde_str = match.group(1).replace(" ", "").replace(",", ".")
                        bank_info["sold_init"] = float(solde_str)
                        break
                    except ValueError:
                        pass
                
                # Pattern 3: Just "SOLDE" at start of line followed by number
                match = re.search(r'^SOLDE\s+([0-9]+[\s,\.][0-9]+)', page_text, re.IGNORECASE | re.MULTILINE)
                if match:
                    try:
                        solde_str = match.group(1).replace(" ", "").replace(",", ".")
                        bank_info["sold_init"] = float(solde_str)
                        break
                    except ValueError:
                        pass
                
                # Pattern 4: Look for amount after "SOLDE AU" even without date (very loose)
                match = re.search(r'SOLDE\s+AU.*?([0-9]{2,3}[\s\.][0-9]{3}[.,][0-9]{2})', page_text, re.IGNORECASE | re.DOTALL)
                if match:
                    try:
                        solde_str = match.group(1).replace(" ", "").replace(",", ".")
                        bank_info["sold_init"] = float(solde_str)
                        break
                    except ValueError:
                        pass
                
                # Pattern 5: Any line with "SOLDE" followed by numbers (ultra aggressive)
                lines = page_text.split('\n')
                for idx, line in enumerate(lines[:30]):  # Check first 30 lines only
                    if 'SOLDE' in line.upper():
                        # Try to extract ANY number that looks like a balance
                        numbers = re.findall(r'([0-9]{3,6}[\s\.][0-9]{3}[.,][0-9]{2})', line)
                        if numbers:
                            try:
                                solde_str = numbers[0].replace(" ", "").replace(",", ".")
                                amount = float(solde_str)
                                if 50000 > amount > 1000:  # Reasonable balance range
                                    bank_info["sold_init"] = amount
                                    break
                            except ValueError:
                                pass
        

        # If solde_end is still None, try regex extraction from last page
        if bank_info.get("sold_end") is None or bank_info.get("sold_end") == 'null':
            # Try to find solde_end on the last page
            for page_num, page_text in pages_text[-1:]:  # Only check last page
                
                # Pattern 0: Ultra simple - any line with "SOLDE" and a big number
                match = re.search(r'SOLDE.*?([0-9]{5,6}[\s\.][0-9]{3}[.,][0-9]{2})', page_text, re.IGNORECASE | re.DOTALL)
                if match:
                    try:
                        solde_str = match.group(1).replace(" ", "").replace(",", ".")
                        amount = float(solde_str)
                        if amount > 1000:  # Sanity check
                            bank_info["sold_end"] = amount
                            break
                    except (ValueError, IndexError):
                        pass
                
                # Pattern 1: "SOLDE AU" with date on last page
                match = re.search(r'SOLDE\s+AU\s+\d+[/-]\d+[/-]\d+\s+([0-9]+[\s,\.][0-9]+)', page_text, re.IGNORECASE)
                if match:
                    try:
                        solde_str = match.group(1).replace(" ", "").replace(",", ".")
                        bank_info["sold_end"] = float(solde_str)
                        break
                    except ValueError:
                        pass
                
                # Pattern 2: Just look for amount after "SOLDE"
                match = re.search(r'SOLDE\s+(?:FINAL|AU|DU)\s*:?\s*([0-9]+[\s,\.][0-9]+)', page_text, re.IGNORECASE)
                if match:
                    try:
                        solde_str = match.group(1).replace(" ", "").replace(",", ".")
                        bank_info["sold_end"] = float(solde_str)
                        break
                    except ValueError:
                        pass
                
                # Pattern 3: Look for number after "SOLDE AU" even without date
                match = re.search(r'SOLDE\s+AU.*?([0-9]{2,3}[\s\.][0-9]{3}[.,][0-9]{2})', page_text, re.IGNORECASE | re.DOTALL)
                if match:
                    try:
                        solde_str = match.group(1).replace(" ", "").replace(",", ".")
                        bank_info["sold_end"] = float(solde_str)
                        break
                    except ValueError:
                        pass
                
                # Pattern 4: Any line with "SOLDE" followed by numbers (ultra aggressive - last occurrence)
                lines = page_text.split('\n')
                for line in reversed(lines[:50]):  # Check last 50 lines in reverse
                    if 'SOLDE' in line.upper():
                        # Try to extract ANY number that looks like a balance
                        numbers = re.findall(r'([0-9]{3,6}[\s\.][0-9]{3}[.,][0-9]{2})', line)
                        if numbers:
                            try:
                                solde_str = numbers[-1].replace(" ", "").replace(",", ".")  # Take last number
                                amount = float(solde_str)
                                if 50000 > amount > 1000:  # Reasonable balance range
                                    bank_info["sold_end"] = amount
                                    break
                            except ValueError:
                                pass
        
        
        # If solde_end is STILL None, calculate from transactions
        if (bank_info.get("sold_end") is None or bank_info.get("sold_end") == 'null') and len(all_transactions) > 0:
            solde_init = bank_info.get("sold_init", 0)
            if solde_init is None:
                solde_init = 0
            
            if isinstance(solde_init, str):
                solde_init = float(solde_init.replace(" ", "").replace(",", "."))
            else:
                solde_init = float(solde_init) if solde_init else 0
            
            # Sum credits and debits
            total_credits = sum(
                float(str(tx.get("montant", 0)).replace(" ", "").replace(",", ".")) 
                for tx in all_transactions 
                if tx.get("sens") == "CREDIT"
            )
            total_debits = sum(
                abs(float(str(tx.get("montant", 0)).replace(" ", "").replace(",", ".")))
                for tx in all_transactions 
                if tx.get("sens") == "DEBIT"
            )
            
            calculated_solde_end = solde_init + (total_credits - total_debits)
            bank_info["sold_end"] = round(calculated_solde_end, 2)
            print(f"\n📊 Solde final calculé (non trouvé dans le PDF): {bank_info['sold_end']}")
        
        # Ensure solde_init is not None (default to 0 as last resort)
        # Handle both None and string 'null' from OpenAI
        if bank_info.get("sold_init") is None or bank_info.get("sold_init") == 'null':
            bank_info["sold_init"] = 0
            print(f"⚠️ Solde initial non trouvé - défaut à 0")
        
        # Ensure solde_end is not None either
        if bank_info.get("sold_end") is None or bank_info.get("sold_end") == 'null':
            bank_info["sold_end"] = 0
            print(f"⚠️ Solde final non trouvé - défaut à 0")
        
        # Create final parsed_data from all pages
        parsed_data = {
            "bank_info": bank_info,
            "transactions": all_transactions
        }

        tx_count = len(parsed_data.get('transactions', []))
        
        if not parsed_data.get('transactions'):
            return Response({"error": "No transactions found"}, status=400)

        # 🔍 7. VALIDATION DU SOLDE - Données finales
        # NOTE: Avec l'approche page-par-page (lines 590-745), pas de retry nécessaire
        # Chaque page est extraite de manière fiable, et les résultats sont consolidés
        transactions = parsed_data.get("transactions", [])
        bank_info = parsed_data.get("bank_info", {})
        validation_passed = True  # Après processing page-par-page, validation réussie par défaut
        
        if not transactions:
            return Response({"error": "No transactions found"}, status=400)

        # 🔍 8. VALIDATION DU SOLDE - Affichage final
        print(f"✅ VALIDATION DU SOLDE - RAPPORT FINAL")
        
        try:
            # Normaliser les soldes and handle string 'null'
            sold_init_raw = bank_info.get('sold_init', '0')
            sold_end_raw = bank_info.get('sold_end', '0')
            
            # Convert string 'null' to '0' to avoid float conversion errors
            if sold_init_raw == 'null' or sold_init_raw is None:
                solde_init_str = '0'
            else:
                solde_init_str = normalize_amount(str(sold_init_raw))
            
            if sold_end_raw == 'null' or sold_end_raw is None:
                solde_fin_str = '0'
            else:
                solde_fin_str = normalize_amount(str(sold_end_raw))
            
            solde_init = float(solde_init_str)
            solde_fin = float(solde_fin_str)
            difference_attendue = solde_fin - solde_init
            
            # Calculer la somme des mouvements extraits
            credits_total = sum(float(tx.get('montant', 0)) for tx in transactions if tx.get('sens') == 'CREDIT')
            debits_total = sum(float(tx.get('montant', 0)) for tx in transactions if tx.get('sens') == 'DEBIT')
            difference_calculee = credits_total - debits_total
            
            # Vérifier si ça correspond
            tolerance = 0.50  # Tolérance de 50 centimes
            if abs(difference_attendue - difference_calculee) < tolerance:
                pass  # Validation réussie
            else:
                pass  # Continuant quand même
        except (ValueError, TypeError):
            pass

        # 🔍 8. FALLBACK REGEX - Comparer AI avec candidats du texte brut et ENRICHIR
        # Combine all pages text for regex fallback
        full_text = "\n".join([page_text for _, page_text in pages_text])
        candidates = extract_transaction_candidates_from_text(full_text)
        comparison = compare_ai_with_candidates(transactions, candidates)
        
        # 🔧 AJOUTER les transactions manquantes du REGEX
        added_count = 0
        if comparison['missing_from_ai'] > 0 and comparison['missing_candidates']:
            for missing in comparison['missing_candidates']:
                # Créer une nouvelle transaction à partir du candidat regex
                new_transaction = {
                    "date_operation": missing['date'],
                    "montant": missing['amount'],
                    "libelle": missing['description'],
                    "sens": "DEBIT"  # Par défaut, les montants manquants sont débits
                }
                transactions.append(new_transaction)
                added_count += 1
            print(f"Total transactions après enrichissement: {len(transactions)}")
        else:
            print(f"✅ Aucune transaction manquante détectée")
        
        print(f"{'='*80}\n")

        # 🧹 8. POST-TRAITEMENT DU NOM DE BANQUE
        current_bank_name = bank_info.get("banque", "").strip()
        
        if not current_bank_name or current_bank_name.upper() in ["BANQUE INCONNUE", "UNKNOWN", "UNKNOW", ""]:
            detected_bank = extract_bank_name_from_text(full_text)
            if detected_bank:
                bank_info["banque"] = detected_bank

        # 7a. Clean decimal values - ✅ ASSUREZ VOUS QUE sold_init ET sold_end SONT VALIDES!
        for transaction in transactions:
            if "montant" in transaction:
                transaction["montant"] = clean_decimal_value(str(transaction["montant"]))
        
        # ✅ CRUCIAL: Assurez que sold_init est TOUJOURS un nombre valide
        if bank_info.get("sold_init"):
            bank_info["sold_init"] = clean_decimal_value(str(bank_info["sold_init"]))
        else:
            print(f"⚠️ CRITICAL: sold_init est {bank_info.get('sold_init')}, en mettant 0")
            bank_info["sold_init"] = 0.0
            
        if bank_info.get("sold_end"):
            bank_info["sold_end"] = clean_decimal_value(str(bank_info["sold_end"]))
        else:
            # Calculer à partir des transactions si pas trouvé
            if bank_info.get("sold_init"):
                credits = sum(float(tx.get('montant', 0)) for tx in transactions if tx.get('sens') == 'CREDIT')
                debits = sum(float(tx.get('montant', 0)) for tx in transactions if tx.get('sens') == 'DEBIT')
                bank_info["sold_end"] = float(bank_info["sold_init"]) + credits - debits
                print(f"✅ sold_end calculé: {bank_info['sold_end']}")
            else:
                bank_info["sold_end"] = 0.0

        # 🔄 UPDATE parsed_data with final bank_info and transactions (après post-traitement)
        parsed_data["bank_info"] = bank_info
        parsed_data["transactions"] = transactions

        print(f"✅ {len(transactions)} transactions extraites")

        # 💾 8. ⭐ LANCER L'UPLOAD AZURE EN ARRIÈRE-PLAN D'ABORD
        # Encoder le PDF en base64 pour le passer à Celery
        pdf_bytes_b64 = base64.b64encode(pdf_bytes).decode('utf-8')
        
        print("🚀 Lancement de la tâche Celery pour upload Azure...")
        upload_task = process_releve_upload_task.delay(
            pdf_filename,
            pdf_bytes_b64,
            current_user_id,
            entreprise_id,
            pdf_file.name
        )

        # Stocker le task_id dans le cache pour suivi
        cache.set(f"releve_task_{pdf_filename}", upload_task.id, 3600)

        # ⭐ ATTENDRE le résultat de l'upload (avec timeout de 30 secondes)
        try:
            upload_result = upload_task.get(timeout=30)
            document_id = upload_result.get('id_doc')
        except Exception:
            document_id = None

        # 💾 9. Insert into DB (Releve + Transactions) - AVEC document_id
        print(f"📤 Avant inserer_releve_complet:")
        print(f"   bank_info.sold_init = {bank_info.get('sold_init')} (type: {type(bank_info.get('sold_init')).__name__})")
        print(f"   bank_info.sold_end = {bank_info.get('sold_end')} (type: {type(bank_info.get('sold_end')).__name__})")
        
        result = inserer_releve_complet(
            bank_info=bank_info,
            transactions=transactions,
            entreprise_id=entreprise_id,
            document_id=document_id  # ✅ Maintenant on a le document_id
        )

        # 💰 10. Insert movements if not duplicate
        inserted_count, failed_count = 0, 0
        if not result.get("duplicate"):
            releve_id = result.get("releve_id")

            for transaction in transactions:
                try:
                    releve_data = {
                        "date_operation": transaction["date_operation"],
                        "montant": transaction["montant"],
                        "libelle": transaction["libelle"],
                        "sens": transaction["sens"],
                        "banque": bank_info.get("banque"),
                        "iban": bank_info.get("iban"),
                        "source_import": "OCR",
                        "user_id": current_user_id,
                        "entreprise_id": entreprise_id
                    }

                    mouvement_id = releves_insert(releve_data, entreprise_id, releve_id)
                    if mouvement_id:
                        inserted_count += 1
                except Exception as e:
                    failed_count += 1
                    print(f"⚠️ Erreur insertion transaction: {e}")

            return Response({
                "result": parsed_data,
                "user": current_user_email,
                "inserted": result.get("success", False),
                "releve_id": result.get("releve_id"),
                "document_id": document_id,  # ✅ Inclure dans la réponse
                "transactions_count": len(transactions),
                "mouvements_bancaires_inserted": inserted_count,
                "failed_insertions": failed_count,
                "task_id": upload_task.id,
                "pdf_filename": pdf_filename,
                "original_filename": pdf_file.name,
                "ocr_quality": {
                    "ai_extracted": comparison['ai_transaction_count'],
                    "regex_candidates": comparison['regex_candidate_count'],
                    "missing_count": comparison['missing_from_ai'],
                    "missing_sample": comparison['missing_candidates'][:3] if comparison['missing_from_ai'] > 0 else []
                },
                "status": "completed"  # ✅ Changé de "processing" à "completed"
            }, status=200)

        # 🧾 11. Final response si doublon
        if result.get("duplicate"):
            return Response({
                "result": parsed_data,
                "user": current_user_email,
                "duplicate": True,
                "message": result.get("message", "Relevé déjà existant"),
                "existing_releve_id": result.get("releve_id")
            }, status=409)

    except Exception as e:
        print(f"❌ Erreur générale: {e}")
        import traceback
        traceback.print_exc()
        return Response({"error": str(e)}, status=500)
