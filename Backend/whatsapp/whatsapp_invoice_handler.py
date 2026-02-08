"""
🆕 Module de traitement intelligent des factures reçues via WhatsApp
Utilise le template cancellation_confirmation pour la confirmation du type
"""

import logging
import json
import re
import base64
import io
from django.core.cache import cache
from django.core.files.uploadedfile import InMemoryUploadedFile

# Import du générateur de messages GPT
from .whatsapp_message_generator import get_message_generator

msg_gen = get_message_generator()

logger = logging.getLogger(__name__)


def process_invoice_from_whatsapp(pdf_bytes, user, entreprise_id, file_name, from_number):
    """
    🎯 Point d'entrée principal pour traiter une facture WhatsApp
    
    Workflow:
    1. Détection automatique du type (vente/achat)
    2. Si ambiguë -> demande confirmation à l'utilisateur via TEMPLATE
    3. Extraction des données via les modules existants
    4. Sauvegarde via les modules existants
    """
    try:
        logger.info("🔍 Démarrage traitement facture WhatsApp")
        
        # 🆕 PAS DE MESSAGE ICI - On détecte d'abord le type
        
        # 1️⃣ DÉTECTION AUTOMATIQUE DU TYPE
        detected_type, confidence = detect_invoice_type(pdf_bytes, file_name)
        
        logger.info(f"🔍 Type détecté: {detected_type} (confiance: {confidence}%)")
        
        # 2️⃣ SI CONFIANCE FAIBLE -> DEMANDER CONFIRMATION VIA TEMPLATE
        if confidence < 70:
            logger.info("⚠️ Confiance faible - envoi template avec boutons interactifs")
            request_invoice_type_confirmation_template(
                user, from_number, pdf_bytes, entreprise_id, 
                file_name, detected_type
            )
            return {
                "status": "pending_confirmation",
                "message": "Template avec boutons envoyé pour confirmation du type"
            }
        
        # 3️⃣ TRAITEMENT AUTOMATIQUE (si confiance élevée)
        return process_invoice_extraction(
            pdf_bytes=pdf_bytes,
            invoice_type=detected_type,
            user=user,
            entreprise_id=entreprise_id,
            file_name=file_name,
            from_number=from_number
        )
        
    except Exception as e:
        logger.error(f"❌ Erreur process_invoice_from_whatsapp: {e}")
        logger.exception("Traceback:")
        raise


def detect_invoice_type(pdf_bytes, file_name):
    """
    🔍 Détecte si c'est une facture de VENTE ou d'ACHAT
    
    Returns:
        tuple: (type, confidence_percentage)
        - type: "vente" ou "achat"
        - confidence: 0-100
    """
    try:
        import fitz  # PyMuPDF
        
        # Extraire le texte du PDF
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        full_text = ""
        for page in doc:
            full_text += page.get_text().lower()
        
        file_name_lower = file_name.lower()
        
        # Mots-clés pour VENTE
        vente_keywords = [
            'client', 'clients', 'facture de vente', 'bon de commande client',
            'votre commande', 'merci de votre achat', 'total à payer',
            'vente', 'sold to', 'invoice to', 'bill to'
        ]
        
        # Mots-clés pour ACHAT
        achat_keywords = [
            'fournisseur', 'supplier', 'facture fournisseur', 'facture d\'achat',
            'bon de commande', 'purchase order', 'votre référence',
            'notre facture', 'payable à', 'remit to'
        ]
        
        # Compter les occurrences
        vente_score = sum(1 for kw in vente_keywords if kw in full_text or kw in file_name_lower)
        achat_score = sum(1 for kw in achat_keywords if kw in full_text or kw in file_name_lower)
        
        # Analyse du nom de fichier (poids plus élevé)
        if 'vente' in file_name_lower or 'client' in file_name_lower:
            vente_score += 3
        if 'achat' in file_name_lower or 'fournisseur' in file_name_lower or 'purchase' in file_name_lower:
            achat_score += 3
        
        total_score = vente_score + achat_score
        
        if total_score == 0:
            return "achat", 50
        
        if vente_score > achat_score:
            confidence = (vente_score / total_score) * 100
            return "vente", confidence
        else:
            confidence = (achat_score / total_score) * 100
            return "achat", confidence
            
    except Exception as e:
        logger.error(f"❌ Erreur detect_invoice_type: {e}")
        return "achat", 50


def request_invoice_type_confirmation_template(user, from_number, pdf_bytes, 
                                               entreprise_id, file_name, suggested_type):
    """
    📱 Demande à l'utilisateur de confirmer le type de facture via TEMPLATE avec boutons
    
    Template: cancellation_confirmation
    Language: en_US
    Variable {{1}}: Nom de l'utilisateur
    Boutons: "Achats" | "Vente"
    """
    try:
        from whatsapp.services import WhatsappService
        
        # Stocker temporairement dans le cache
        cache_key = f"pending_invoice_{from_number}_{user.id}"
        cache.set(cache_key, {
            "pdf_bytes": pdf_bytes,
            "entreprise_id": entreprise_id,
            "file_name": file_name,
            "suggested_type": suggested_type
        }, timeout=600)  # 10 minutes
        
        # Obtenir le nom complet de l'utilisateur
        user_name = f"{user.first_name} {user.last_name}".strip()
        if not user_name:
            user_name = user.email or "Client"
        
        logger.info(f"📤 Envoi template confirmation à {from_number}")
        logger.info(f"👤 Nom utilisateur: {user_name}")
        logger.info(f"📄 Fichier: {file_name}")
        logger.info(f"💡 Type suggéré: {suggested_type}")
        
        # 🎯 ESSAYER D'ENVOYER LE TEMPLATE AZURE
        whatsapp_service = WhatsappService()
        receipt = whatsapp_service.send_invoice_type_confirmation_template(
            recipient_number=from_number,
            user_name=user_name
        )
        
        if receipt:
            logger.info(f"✅ Template confirmation envoyé - Message ID: {receipt.message_id}")
        else:
            # ⚠️ FALLBACK : Si le template échoue, envoyer un message texte structuré
            logger.warning("⚠️ Template non disponible - Utilisation d'un message texte structuré")
            from whatsapp.views import send_automated_response
            
            # Message qui imite le template
            fallback_message = (
                f"Bonjour {user_name},\n\n"
                f"Merci de nous confirmer le type de facture concernée :\n\n"
                f"👉 S'agit-il d'une facture de vente ou d'une facture d'achat ?\n\n"
                f"📄 Fichier reçu: {file_name}\n\n"
                f"Veuillez répondre:\n"
                f"🔹 *ACHAT* ou *A* pour une facture d'achat (fournisseur)\n"
                f"🔹 *VENTE* ou *V* pour une facture de vente (client)\n\n"
                f"💡 Type suggéré: {suggested_type.upper()}\n\n"
                f"Merci de votre collaboration."
            )
            
            send_automated_response(from_number, fallback_message)
            logger.info("✅ Message de confirmation fallback envoyé")
        
    except Exception as e:
        logger.error(f"❌ Erreur request_invoice_type_confirmation_template: {e}")
        logger.exception("Traceback:")
        raise


def process_invoice_extraction(pdf_bytes, invoice_type, user, 
                               entreprise_id, file_name, from_number):
    """
    📊 Extrait les données de la facture puis sauvegarde
    
    Args:
        invoice_type: "vente" ou "achat"
    """
    try:
        logger.info(f"📊 Extraction {invoice_type} pour {file_name}")
        
        # 🆕 MESSAGE DE TRAITEMENT EN COURS (après confirmation)
        user_name = f"{user.first_name} {user.last_name}".strip() or user.email
        processing_msg = msg_gen.generate_facture_processing_message(
            invoice_type=invoice_type,
            client_name=user_name,
            montant_ttc=0  # On ne connaît pas encore le montant
        )
        from whatsapp.views import send_automated_response
        send_automated_response(from_number, processing_msg)
        
        # 1️⃣ EXTRACTION via les modules existants
        if invoice_type == "vente":
            extracted_data = extract_invoice_vente_whatsapp(pdf_bytes, user)
        else:
            extracted_data = extract_invoice_achat_whatsapp(pdf_bytes, user)
        
        if not extracted_data or "error" in extracted_data:
            raise Exception(f"Échec extraction: {extracted_data.get('error', 'Erreur inconnue')}")
        
        logger.info(f"✅ Extraction réussie: {extracted_data}")
        
        # 2️⃣ SAUVEGARDE via les modules existants
        if invoice_type == "vente":
            save_result = save_vente_whatsapp(
                extracted_data, pdf_bytes, user, entreprise_id, file_name
            )
        else:
            save_result = save_achat_whatsapp(
                extracted_data, pdf_bytes, user, entreprise_id, file_name
            )
        
        if not save_result or "error" in save_result:
            raise Exception(f"Échec sauvegarde: {save_result.get('error', 'Erreur inconnue')}")
        
        logger.info(f"✅ Sauvegarde réussie: {save_result}")
        
        # 3️⃣ CONFIRMATION À L'UTILISATEUR (avec les vraies données)
        send_success_confirmation(
            from_number, invoice_type, extracted_data, file_name
        )
        
        return {
            "status": "success",
            "invoice_type": invoice_type,
            "extracted_data": extracted_data,
            "save_result": save_result
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur process_invoice_extraction: {e}")
        logger.exception("Traceback:")
        
        from whatsapp.views import send_automated_response
        message = msg_gen.generate_error_message(
            error_message=str(e)[:150],
            context=f"Type: {invoice_type}, Fichier: {file_name}"
        )
        send_automated_response(from_number, message)
        raise


# ========================================
# 📊 EXTRACTION DES FACTURES
# ========================================

def extract_invoice_vente_whatsapp(pdf_bytes, user):
    """Utilise le module Ventes/views/extract_invoice.py"""
    try:
        from Ventes.views.extract_invoice import client as openai_client
        from Ventes.views.extract_invoice import deployment_name
        import fitz
        
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        full_text = ""
        for page in doc:
            full_text += page.get_text()
        
        if not full_text.strip():
            return {"error": "PDF ne contient pas de texte extractible"}
        
        system_prompt = """
        You are a specialist in comprehending receipts and invoices.
        Input invoice text will be provided to you,
        and your task is to respond to questions based on the content.
        """
        
        user_prompt = f"""
        Here is the invoice text:

        {full_text}

        Extract all relevant invoice fields value as JSON:
        {{
            "fields": [
                {{"label": "Date de la facture", "value": ""}},
                {{"label": "Client", "value": ""}}, 
                {{"label": "Numero de facture", "value": ""}}, 
                {{"label": "Type", "value": ""}},
                {{"label": "Devise", "value": ""}},
                {{"label": "HT", "value": ""}},
                {{"label": "TVA", "value": ""}},
                {{"label": "TTC", "value": ""}}
            ]
        }}

        Return a complete and valid JSON object. Don't show any other text in the JsonResponse.
        If the returned JSON contains ```json or ```, remove them.
        """
        
        completion = openai_client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        
        output_text = completion.choices[0].message.content.strip()
        output_text = output_text.replace('```json', '').replace('```', '').strip()
        
        try:
            result = json.loads(output_text)
            return result
        except json.JSONDecodeError:
            logger.error(f"⚠️ JSON invalide: {output_text}")
            return {"result": output_text}
        
    except Exception as e:
        logger.error(f"❌ Erreur extract_invoice_vente_whatsapp: {e}")
        return {"error": str(e)}


def extract_invoice_achat_whatsapp(pdf_bytes, user):
    """Utilise le module Achats/views/extract_invoice.py"""
    try:
        from Achats.views.extract_invoice import client as openai_client
        from Achats.views.extract_invoice import deployment_name
        import fitz
        
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        full_text = ""
        for page in doc:
            full_text += page.get_text()
        
        if not full_text.strip():
            return {"error": "PDF ne contient pas de texte extractible"}
        
        system_prompt = """
        You are a specialist in comprehending receipts and invoices.
        Input invoice text will be provided to you,
        and your task is to respond to questions based on the content.
        """
        
        user_prompt = f"""
        Here is the invoice text:

        {full_text}

        Extract all relevant invoice fields value as JSON:
        {{
            "fields": [
                {{"label": "Date de la facture", "value": ""}},
                {{"label": "Fournisseurs", "value": ""}}, 
                {{"label": "Numero de facture", "value": ""}}, 
                {{"label": "Catégorie de dépense", "value": ""}}, 
                {{"label": "Type", "value": ""}},
                {{"label": "Devise", "value": ""}},
                {{"label": "HT", "value": ""}},
                {{"label": "TVA", "value": ""}},
                {{"label": "TTC", "value": ""}}
            ]
        }}

        Return a complete and valid JSON object. Don't show any other text.
        """
        
        completion = openai_client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        
        output_text = completion.choices[0].message.content.strip()
        output_text = output_text.replace('```json', '').replace('```', '').strip()
        
        try:
            result = json.loads(output_text)
            return result
        except json.JSONDecodeError:
            logger.error(f"⚠️ JSON invalide: {output_text}")
            return {"result": output_text}
        
    except Exception as e:
        logger.error(f"❌ Erreur extract_invoice_achat_whatsapp: {e}")
        return {"error": str(e)}


# ========================================
# 💾 SAUVEGARDE DES FACTURES
# ========================================

def save_vente_whatsapp(extracted_data, pdf_bytes, user, entreprise_id, file_name):
    """Utilise la logique de save_ventes.py"""
    try:
        from Ventes.services import ventes_insert
        from Achats.services.categorie import get_categorie_id_by_libelle, get_compte_principal_by_categorie_id
        from Achats.services.insert_ligne_facture import insert_ligne_facture
        from utils.azure_storage import storage_file
        from utils.parse_amount import parse_amount
        
        fields = extracted_data.get("fields", [])
        data_dict = {field["label"]: field["value"] for field in fields}
        
        logger.info(f"📊 Données extraites: {data_dict}")
        
        pdf_file = create_in_memory_file(pdf_bytes, file_name)
        id_doc = storage_file(file_name, pdf_file, "ventes", user.email, user.id)
        
        logger.info(f"✅ PDF uploadé: {id_doc}")
        
        categorie = data_dict.get("Catégorie de vente", "Vente Générale")
        categorie_id = get_categorie_id_by_libelle(categorie, entreprise_id)
        compte_principal = get_compte_principal_by_categorie_id(categorie_id)
        
        facture_data = {
            'date': '',
            'taille': len(pdf_bytes),
            'date_facture': data_dict.get("Date de la facture", ""),
            'client': data_dict.get("Client", ""),
            'categorie_vente': categorie,
            'numero_facture': data_dict.get("Numero de facture", ""),
            'type': data_dict.get("Type", "Vente"),
            'devise': data_dict.get("Devise", "MAD"),
            'ht': parse_amount(data_dict.get("HT", "0")),
            'tva': parse_amount(data_dict.get("TVA", "0")),
            'ttc': parse_amount(data_dict.get("TTC", "0")),
            'categorie_id': categorie_id,
            'id_journal': 2,
            'id_doc': id_doc,
            'is_existing': False
        }
        
        logger.info(f"💾 Sauvegarde facture vente: {facture_data}")
        
        res = ventes_insert(facture_data, entreprise_id)
        
        if isinstance(res, dict) and res.get("status") == "exists":
            logger.warning("⚠️ Facture déjà existante")
            return {
                "status": "duplicate",
                "message": res.get("message", "Facture déjà existante")
            }
        
        id_facture = res.get("facture_id")
        
        ht = facture_data['ht']
        tva = facture_data['tva']
        ttc = facture_data['ttc']
        taux_tva = f"{(tva/ht*100):.2f} %" if ht and tva else "0 %"
        
        facture_infos = {
            "compte": f"{compte_principal}-{categorie}",
            "description": categorie,
            "montant_ht": ht,
            "taux_tva": taux_tva,
            "montant_ttc": ttc
        }
        
        insert_ligne_facture(id_facture, facture_infos)
        
        logger.info(f"✅ Facture vente sauvegardée: {id_facture}")
        
        return {
            "status": "success",
            "facture_id": id_facture,
            "facture_data": facture_data
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur save_vente_whatsapp: {e}")
        logger.exception("Traceback:")
        return {"error": str(e)}


def save_achat_whatsapp(extracted_data, pdf_bytes, user, entreprise_id, file_name):
    """Utilise la logique de save_achats.py"""
    try:
        from Achats.services.insert_achat import achats_insert
        from Achats.services.categorie import get_categorie_id_by_libelle, get_compte_principal_by_categorie_id
        from Achats.services.insert_ligne_facture import insert_ligne_facture
        from Achats.services.insert_immobilisation import insert_immobilisation
        from utils.azure_storage import storage_file
        from utils.parse_amount import parse_amount
        
        fields = extracted_data.get("fields", [])
        data_dict = {field["label"]: field["value"] for field in fields}
        
        logger.info(f"📊 Données extraites: {data_dict}")
        
        pdf_file = create_in_memory_file(pdf_bytes, file_name)
        id_doc = storage_file(file_name, pdf_file, "achats", user.email, user.id)
        
        logger.info(f"✅ PDF uploadé: {id_doc}")
        
        categorie = data_dict.get("Catégorie de dépense", "Achat Général")
        categorie_id = get_categorie_id_by_libelle(categorie, entreprise_id)
        compte_principal = get_compte_principal_by_categorie_id(categorie_id)
        
        facture_data = {
            'date': '',
            'taille': len(pdf_bytes),
            'date_facture': data_dict.get("Date de la facture", ""),
            'fournisseur': data_dict.get("Fournisseurs", ""),
            'categorie_depense': categorie,
            'numero_facture': data_dict.get("Numero de facture", ""),
            'type': data_dict.get("Type", "Achat"),
            'devise': data_dict.get("Devise", "MAD"),
            'ht': parse_amount(data_dict.get("HT", "0")),
            'tva': parse_amount(data_dict.get("TVA", "0")),
            'ttc': parse_amount(data_dict.get("TTC", "0")),
            'id_journal': 1,
            'categorie_id': categorie_id,
            'id_doc': id_doc,
            'is_editing': False
        }
        
        logger.info(f"💾 Sauvegarde facture achat: {facture_data}")
        
        res = achats_insert(facture_data, entreprise_id)
        
        if isinstance(res, dict) and res.get("status") == "exists":
            logger.warning("⚠️ Facture déjà existante")
            return {
                "status": "duplicate",
                "message": res.get("message", "Facture déjà existante")
            }
        
        id_facture = res.get("facture_id")
        
        ht = facture_data['ht']
        tva = facture_data['tva']
        ttc = facture_data['ttc']
        taux_tva = f"{(tva/ht*100):.2f} %" if ht and tva else "0 %"
        
        facture_infos = {
            "compte": f"{compte_principal}-{categorie}",
            "description": categorie,
            "montant_ht": ht,
            "taux_tva": taux_tva,
            "montant_ttc": ttc
        }
        
        insert_ligne_facture(id_facture, facture_infos)
        
        keywords = ["immobilisation", "immobilas", "immobili"]
        if any(k.lower() in categorie.lower() for k in keywords):
            logger.info("🧱 Catégorie immobilisation détectée")
            insert_immobilisation(
                facture_id=id_facture,
                libelle=categorie,
                compte_immobilisation=compte_principal
            )
        
        logger.info(f"✅ Facture achat sauvegardée: {id_facture}")
        
        return {
            "status": "success",
            "facture_id": id_facture,
            "facture_data": facture_data
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur save_achat_whatsapp: {e}")
        logger.exception("Traceback:")
        return {"error": str(e)}


# ========================================
# 🛠️ UTILITAIRES
# ========================================

def create_in_memory_file(pdf_bytes, file_name):
    """Crée un InMemoryUploadedFile compatible avec storage_file"""
    pdf_io = io.BytesIO(pdf_bytes)
    return InMemoryUploadedFile(
        file=pdf_io,
        field_name='pdf',
        name=file_name,
        content_type='application/pdf',
        size=len(pdf_bytes),
        charset=None
    )


def send_success_confirmation(from_number, invoice_type, extracted_data, file_name):
    """Envoie un message de confirmation détaillé"""
    try:
        from whatsapp.views import send_automated_response
        from utils.parse_amount import parse_amount
        
        fields = extracted_data.get("fields", [])
        data_dict = {field["label"]: field["value"] for field in fields}
        
        # Générer le message de succès via GPT
        if invoice_type == "vente":
            numero = data_dict.get("Numero de facture", "")
            client_name = data_dict.get("Client", "")
        else:
            numero = data_dict.get("Numero de facture", "")
            client_name = data_dict.get("Fournisseurs", "")
        
        # 🆕 Utiliser parse_amount pour gérer "11988.00 MAD" → 11988.0
        montant_ttc_str = data_dict.get("TTC", "0")
        montant_ttc = parse_amount(montant_ttc_str)
        
        logger.info(f"💰 Montant TTC brut: '{montant_ttc_str}' → Parsé: {montant_ttc}")
        
        message = msg_gen.generate_facture_success_message(
            numero=numero,
            invoice_type=invoice_type,
            client_name=client_name,
            montant_ttc=montant_ttc
        )
        
        send_automated_response(from_number, message)
        
    except Exception as e:
        logger.error(f"❌ Erreur send_success_confirmation: {e}")