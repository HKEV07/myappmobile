"""
Tâche Celery pour extraction complète d'un relevé bancaire.
Lance tout le traitement (extraction OCR + insertion en base) de manière asynchrone.
"""
from celery import shared_task
from django.core.cache import cache
import json
import traceback


def update_task_status(task_id, status, progress, message=None):
    """
    Mettre à jour le statut de la tâche à la fois dans Celery et le cache.
    Permet de fonctionner avec le mode EAGER de Celery.
    """
    cache_data = {
        "task_id": task_id,
        "status": status,
        "progress": progress,
        "message": message or ""
    }
    # Stocker en cache avec TTL de 24h
    cache.set(f"releve_import_status_{task_id}", cache_data, 86400)


@shared_task(bind=True, name='Relives_bancaires.tasks_extract_releve.extract_releve_task')
def extract_releve_task(self, pdf_filename, pdf_bytes, user_id, user_name, entreprise_id, original_filename, user_email):
    """
    ⭐ TÂCHE PRINCIPAL: Extraction complète d'un relevé bancaire
    
    Fait exactement ce que extract_bank_statement fait, mais de manière asynchrone.
    Permet au frontend de ne pas attendre.
    
    Args:
        self: Instance Celery
        pdf_filename: Nom du fichier avec timestamp
        pdf_bytes: Contenu du PDF en bytes
        user_id: ID utilisateur
        user_name: Nom utilisateur
        entreprise_id: ID entreprise
        original_filename: Nom original du fichier
        user_email: Email utilisateur
    """
    try:
        print(f"\n{'='*80}")
        print(f"🚀 DÉMARRAGE EXTRACTION RELEVE - Task ID: {self.request.id}")
        print(f"   Fichier: {pdf_filename}")
        print(f"   User: {user_name} ({user_id})")
        print(f"   Entreprise: {entreprise_id}")
        print(f"{'='*80}\n")

        # Import local pour éviter les dépendances circulaires
        import fitz
        import re
        from openai import AzureOpenAI
        import os
        from dotenv import load_dotenv
        from Relives_bancaires.services import inserer_releve_complet, releves_insert
        from Relives_bancaires.tasks import process_releve_upload_task
        from Relives_bancaires.views.ocr_releves_bancaires import (
            call_openai_with_text,
            normalize_amount,
            clean_decimal_value,
            extract_bank_name_from_text,
            extract_transaction_candidates_from_text,
            compare_ai_with_candidates
        )

        load_dotenv()
        client = AzureOpenAI(
            api_key=os.getenv("AZURE_OPENAI_KEY"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_version="2024-02-15-preview"
        )

        # Étape 1: Extraction OCR (mise à jour du statut)
        self.update_state(state='PROGRESS', meta={
            'message': 'Extraction du texte du PDF...',
            'progress': 10
        })
        update_task_status(self.request.id, 'processing', 10, 'Extraction du texte du PDF...')
        print("📖 Étape 1: Extraction du texte OCR...")

        # Lire le PDF
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        pages_text = []
        for page_num, page in enumerate(doc):
            page_text = page.get_text()
            if page_text.strip():
                pages_text.append((page_num + 1, page_text))
        
        if not pages_text:
            raise Exception("No extractable text found (possibly scanned).")

        print(f"✅ {len(pages_text)} pages extraites")

        # Étape 2: Processing page-by-page via OpenAI
        self.update_state(state='PROGRESS', meta={
            'message': 'Traitement des pages avec OpenAI...',
            'progress': 30
        })
        update_task_status(self.request.id, 'processing', 30, 'Traitement des pages avec OpenAI...')
        print(f"🤖 Étape 2: Traitement {len(pages_text)} pages...")

        all_transactions = []
        bank_info = {}
        
        system_prompt = """You are a HIGHLY specialized bank statement analyst with 20+ years of experience.
Your ONLY task: Extract transactions from bank statements with ABSOLUTE 100% precision.

CRITICAL RULES - DO NOT BREAK THESE:
1. NEVER EVER SKIP TRANSACTIONS - extract EVERY SINGLE LINE that contains a date, amount, and description
2. SMALL AMOUNTS (<100 MAD) are CRITICAL - do NOT skip taxes, fees, commissions, transfers, or small payments
3. DUPLICATE PREVENTION: Multiple identical amounts on same date = separate transactions (count each one)
4. Look for patterns: DATE | DESCRIPTION | AMOUNT
5. NEVER assume "too small to matter" - every 0.50 MAD counts in the final balance validation
6. Validate math: Sum(CREDIT) - Sum(DEBIT) MUST equal (sold_end - sold_init)"""

        for page_num, page_text in pages_text:
            user_prompt = f"""⚠️ CRITICAL: Extract ALL transactions visible on PAGE {page_num} of {len(pages_text)} ONLY.

BANK STATEMENT PAGE {page_num}:
{page_text}

📤 RETURN FORMAT (VALID JSON ONLY):
{{
    "bank_info": {{
        "banque": "Bank name or null",
        "iban": "IBAN or null",
        "sold_init": "Opening balance or null",
        "sold_end": "Closing balance or null"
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
            
            ai_result = call_openai_with_text(system_prompt, user_prompt, page_num)
            
            if not ai_result["success"]:
                print(f"⚠️ OpenAI error page {page_num}: {ai_result['error']}")
                continue
            
            page_data = ai_result["data"]
            page_bank_info = page_data.get("bank_info", {})
            
            # Merge bank_info
            if not bank_info and page_bank_info:
                bank_info = page_bank_info
            else:
                if page_bank_info.get("sold_init") and not bank_info.get("sold_init"):
                    bank_info["sold_init"] = page_bank_info.get("sold_init")
                if page_bank_info.get("sold_end"):
                    bank_info["sold_end"] = page_bank_info.get("sold_end")
                if page_bank_info.get("banque") and not bank_info.get("banque"):
                    bank_info["banque"] = page_bank_info.get("banque")
                if page_bank_info.get("iban") and not bank_info.get("iban"):
                    bank_info["iban"] = page_bank_info.get("iban")
            
            page_txs = page_data.get("transactions", [])
            print(f"✅ Page {page_num}: {len(page_txs)} transactions")
            all_transactions.extend(page_txs)

        # Clean soldes
        if bank_info.get("sold_init") is None or bank_info.get("sold_init") == 'null':
            bank_info["sold_init"] = 0
        
        if bank_info.get("sold_end") is None or bank_info.get("sold_end") == 'null':
            bank_info["sold_end"] = 0

        # FALLBACK regex
        full_text = "\n".join([page_text for _, page_text in pages_text])
        candidates = extract_transaction_candidates_from_text(full_text)
        comparison = compare_ai_with_candidates(all_transactions, candidates)
        
        if comparison['missing_from_ai'] > 0:
            for missing in comparison['missing_candidates']:
                new_transaction = {
                    "date_operation": missing['date'],
                    "montant": missing['amount'],
                    "libelle": missing['description'],
                    "sens": "DEBIT"
                }
                all_transactions.append(new_transaction)
            print(f"✅ {len(comparison['missing_candidates'])} transactions ajoutées via regex")

        # Clean values
        for transaction in all_transactions:
            if "montant" in transaction:
                transaction["montant"] = clean_decimal_value(str(transaction["montant"]))
        
        if bank_info.get("sold_init"):
            bank_info["sold_init"] = clean_decimal_value(str(bank_info["sold_init"]))
        
        if bank_info.get("sold_end"):
            bank_info["sold_end"] = clean_decimal_value(str(bank_info["sold_end"]))

        # Sécuriser l'accès à bank_info et à la clé 'banque'
        if not isinstance(bank_info, dict):
            bank_info = {}
        current_bank_name = bank_info.get("banque", "")
        if current_bank_name is None:
            current_bank_name = ""
        current_bank_name = str(current_bank_name).strip()
        if not current_bank_name or current_bank_name.upper() in ["BANQUE INCONNUE", "UNKNOWN", "UNKNOW", ""]:
            detected_bank = extract_bank_name_from_text(full_text)
            if detected_bank:
                bank_info["banque"] = detected_bank

        if not all_transactions:
            error_result = {
                'success': False,
                'error': 'No transactions found',
                'exception_type': 'NoTransactionsFound',
                'bank_info': bank_info
            }
            self.update_state(state='FAILURE', meta=error_result)
            update_task_status(self.request.id, 'error', 0, 'Erreur: No transactions found')
            return error_result

        if not all_transactions:
            raise Exception("No transactions found")

        # Étape 3: Insertion en base de données
        self.update_state(state='PROGRESS', meta={
            'message': 'Insertion des transactions en base...',
            'progress': 50
        })
        update_task_status(self.request.id, 'processing', 50, 'Insertion des transactions en base...')
        self.update_state(state='PROGRESS', meta={
            'message': f'Insertion de {len(all_transactions)} transactions...',
            'progress': 50
        })
        print(f"💾 Étape 3: Insertion des {len(all_transactions)} transactions...")

        result = inserer_releve_complet(
            bank_info=bank_info,
            transactions=all_transactions,
            entreprise_id=entreprise_id,
            document_id=None
        )

        if result.get('duplicate'):
            print(f"⚠️ Relevé déjà existant")
            return {
                'success': False,
                'error': 'Relevé déjà existant',
                'duplicate': True
            }

        releve_id = result.get('releve_id')
        if not releve_id:
            raise Exception("Échec insertion du relevé")

        print(f"✅ Relevé créé avec ID: {releve_id}")

        # ✅ IMPORTANT: Les mouvements ont déjà été créés par inserer_releve_complet
        # Utiliser les IDs retournés au lieu de les recréer
        mouvements_ids = result.get('mouvements_ids', [])
        inserted_count = len(mouvements_ids)
        
        print(f"✅ {inserted_count} mouvements créés par inserer_releve_complet")

        # Étape 4: Upload Azure
        self.update_state(state='PROGRESS', meta={
            'message': 'Upload du PDF vers Azure...',
            'progress': 80
        })
        print("☁️ Étape 4: Upload Azure...")

        pdf_bytes_b64 = __import__('base64').b64encode(pdf_bytes).decode('utf-8')
        
        try:
            upload_task = process_releve_upload_task.apply_async(args=[
                pdf_filename,
                pdf_bytes_b64,
                user_id,
                entreprise_id,
                original_filename,
                releve_id
            ], countdown=0)  # Lancer immédiatement
            
            print(f"📤 Upload task lancée: {upload_task.id}")
        except Exception as e:
            print(f"⚠️ Erreur upload: {e}")

        # Étape 5: Finalisation
        self.update_state(state='PROGRESS', meta={
            'message': 'Finalisation...',
            'progress': 95
        })
        update_task_status(self.request.id, 'processing', 95, 'Finalisation...')

        print(f"\n{'='*80}")
        print(f"✅ EXTRACTION COMPLÉTÉE")
        print(f"   Relevé: {releve_id}")
        print(f"   Transactions: {len(all_transactions)}")
        print(f"   Insérées: {inserted_count}")
        print(f"{'='*80}\n")

        # ✅ IMPORTANT: Mettre à jour l'état à SUCCESS
        result = {
            'success': True,
            'releve_id': releve_id,
            'transactions_count': len(all_transactions),
            'mouvements_inserted': inserted_count,
            'message': f'{inserted_count} transactions importées avec succès'
        }
        
        self.update_state(state='SUCCESS', meta=result)
        update_task_status(self.request.id, 'completed', 100, f'{inserted_count} transactions importées avec succès')
        return result

    except Exception as e:
        print(f"\n❌ ERREUR EXTRACTION:")
        print(f"   {str(e)}")
        import traceback
        tb = traceback.format_exc()
        print(tb)
        print(f"{'='*80}\n")
        # Retourner un dict d'échec au lieu d'une exception brute pour éviter la corruption du résultat Celery
        return {
            'success': False,
            'error': str(e),
            'exception_type': type(e).__name__,
            'traceback': tb
        }