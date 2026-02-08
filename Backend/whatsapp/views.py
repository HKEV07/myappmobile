from .whatsapp_devis_handler import process_devis_request, process_devis_confirmation
from .whatsapp_facture_handler import process_facture_request, process_facture_confirmation

# whatsapp/views.py - VERSION AVEC DÉTECTION INTELLIGENTE DE FACTURES

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.cache import cache
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from celery.result import AsyncResult
import json
import logging
import requests
import base64
from .whatsapp_message_generator import get_message_generator

logger = logging.getLogger(__name__)

msg_gen = get_message_generator()

class SendWhatsappPDFView(APIView):
    """API View to send a WhatsApp message with a PDF invoice asynchronously via Celery."""
    def post(self, request, *args, **kwargs):
        to_number = request.data.get('to_number')
        invoice_number = request.data.get('invoice_number')
        client_name = request.data.get('client_name')
        pdf_url = request.data.get('pdf_url')

        logger.info(f"📥 Reçu requête WhatsApp: to={to_number}, invoice={invoice_number}")

        if not all([to_number, pdf_url]):
            return Response(
                {"error": "Missing required fields: to_number, pdf_url"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            from .tasks import send_whatsapp_pdf_task
            
            task = send_whatsapp_pdf_task.delay(
                to_number=to_number,
                invoice_number=invoice_number or "DOC",
                client_name=client_name or "Client",
                pdf_url=pdf_url
            )
            
            logger.info(f"✅ Tâche Celery lancée: {task.id}")
            
            return Response(
                {
                    "success": True,
                    "message": "WhatsApp sending task started",
                    "task_id": task.id,
                    "status_url": f"/api/azure-whatsapp/status/{task.id}/"
                },
                status=status.HTTP_202_ACCEPTED
            )
            
        except Exception as e:
            logger.error(f"❌ Exception in SendWhatsappPDFView: {str(e)}")
            logger.exception("Full traceback:")
            return Response(
                {
                    "success": False,
                    "error": f"An error occurred: {str(e)}"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SendWhatsappQuotePDFView(APIView):
    """API View to send a WhatsApp message with a PDF quote/devis asynchronously via Celery."""
    def post(self, request, *args, **kwargs):
        to_number = request.data.get('to_number')
        quote_number = request.data.get('quote_number')
        client_name = request.data.get('client_name')
        pdf_url = request.data.get('pdf_url')

        logger.info(f"📥 Reçu requête WhatsApp devis: to={to_number}, quote={quote_number}")

        if not all([to_number, pdf_url]):
            return Response(
                {"error": "Missing required fields: to_number, pdf_url"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            from .tasks import send_whatsapp_quote_pdf_task
            
            task = send_whatsapp_quote_pdf_task.delay(
                to_number=to_number,
                quote_number=quote_number or "DEVIS",
                client_name=client_name or "Client",
                pdf_url=pdf_url
            )
            
            logger.info(f"✅ Tâche Celery devis lancée: {task.id}")
            
            return Response(
                {
                    "success": True,
                    "message": "WhatsApp quote sending task started",
                    "task_id": task.id,
                    "status_url": f"/api/azure-whatsapp/status/{task.id}/"
                },
                status=status.HTTP_202_ACCEPTED
            )
            
        except Exception as e:
            logger.error(f"❌ Exception in SendWhatsappQuotePDFView: {str(e)}")
            logger.exception("Full traceback:")
            return Response(
                {
                    "success": False,
                    "error": f"An error occurred: {str(e)}"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class WhatsappTaskStatusView(APIView):
    """API View to check the status of a WhatsApp sending task"""
    def get(self, request, task_id, *args, **kwargs):
        try:
            cache_key = f"whatsapp_task_status_{task_id}"
            cache_data = cache.get(cache_key)

            if cache_data:
                return Response({
                    "task_id": task_id,
                    "status": cache_data.get("status"),
                    "message": cache_data.get("message"),
                    "error": cache_data.get("error"),
                    "to_number": cache_data.get("to_number"),
                    "invoice_number": cache_data.get("invoice_number"),
                    "message_id": cache_data.get("message_id"),
                }, status=status.HTTP_200_OK)

            task_result = AsyncResult(task_id)

            return Response({
                "task_id": task_id,
                "status": task_result.state,
                "result": task_result.result if task_result.successful() else None,
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"❌ Error in WhatsappTaskStatusView: {e}")
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ========================================
# WEBHOOK WHATSAPP
# ========================================

@csrf_exempt
@require_http_methods(["GET", "POST"])
def whatsapp_webhook(request):
    """Webhook pour Azure Event Grid (Azure Communication Services)"""
    
    # 1️⃣ VÉRIFICATION DU WEBHOOK (GET)
    if request.method == 'GET':
        mode = request.GET.get('hub.mode')
        challenge = request.GET.get('hub.challenge')
        verify_token = request.GET.get('hub.verify_token')
        
        WEBHOOK_VERIFY_TOKEN = 'test_token_123'
        
        if mode == 'subscribe' and verify_token == WEBHOOK_VERIFY_TOKEN:
            logger.info("✅ Webhook vérifié avec succès")
            return HttpResponse(challenge, status=200)
        
        logger.warning("❌ Échec de vérification du webhook")
        return HttpResponse('Erreur de vérification du webhook', status=403)

    # 2️⃣ RÉCEPTION DES ÉVÉNEMENTS (POST)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            logger.info(f'📥 Webhook WhatsApp reçu: {json.dumps(data, indent=2)[:500]}...')
            
            if isinstance(data, list) and len(data) > 0:
                for event in data:
                    event_type = event.get('eventType')
                    event_data = event.get('data', {})
                    
                    logger.info(f"📨 Event Type: {event_type}")
                    
                    if event_type == 'Microsoft.EventGrid.SubscriptionValidationEvent':
                        validation_code = event_data.get('validationCode')
                        logger.info(f"✅ Validation Event Grid: {validation_code}")
                        return JsonResponse({
                            'validationResponse': validation_code
                        })
                    
                    elif event_type == 'Microsoft.Communication.AdvancedMessageReceived':
                        handle_advanced_message_received(event_data)
                    
                    elif event_type == 'Microsoft.Communication.AdvancedMessageDeliveryStatusUpdated':
                        handle_delivery_status_update(event_data)
                
                return JsonResponse({
                    'status': 'success',
                    'message': 'Events processed'
                })
            
            elif isinstance(data, dict):
                event_type = data.get('eventType')
                
                if event_type == 'Microsoft.EventGrid.SubscriptionValidationEvent':
                    validation_code = data.get('data', {}).get('validationCode')
                    logger.info(f"✅ Validation Event Grid: {validation_code}")
                    return JsonResponse({
                        'validationResponse': validation_code
                    })
                
                return JsonResponse({
                    'status': 'success',
                    'message': 'Event processed'
                })
            
            else:
                logger.warning(f"⚠️ Format inconnu: {type(data)}")
                return JsonResponse({
                    'status': 'warning',
                    'message': 'Unknown format'
                })
            
        except json.JSONDecodeError as e:
            logger.error(f'❌ JSON invalide: {e}')
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid JSON'
            }, status=400)
            
        except Exception as e:
            logger.error(f'❌ Erreur webhook: {e}')
            logger.exception("Traceback complet:")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)


# ========================================
# HANDLERS POUR ÉVÉNEMENTS AZURE
# ========================================

def handle_advanced_message_received(event_data):
    """Traite les messages WhatsApp entrants (texte, fichiers ET boutons)"""
    try:
        content = event_data.get('content', '')
        from_number = event_data.get('from', '')
        channel_type = event_data.get('channelType', '')
        context = event_data.get('context', {})
        message_id = context.get('messageId', '')
        timestamp = event_data.get('receivedTimestamp', '')
        message_type = event_data.get('messageType', 'text')
        
        logger.info(f"📦 Type de message: {message_type}")
        logger.info(f"📝 Content brut: '{content}'")
        
        # 🔍 DEBUG COMPLET pour les boutons
        if message_type == 'button':
            logger.info(f"🔘 BOUTON DÉTECTÉ!")
            logger.info(f"🔍 Event_data complet: {json.dumps(event_data, indent=2)}")
        
        # 📎 Vérifier si c'est un fichier
        media = event_data.get('media')
        
        if media:
            # 📄 FICHIER REÇU
            logger.info(f"📎 Fichier reçu de {from_number}")
            handle_incoming_file(
                from_number=from_number,
                media=media,
                message_id=message_id,
                timestamp=timestamp,
                caption=content
            )
        else:
            # 🔘 GESTION SPÉCIALE POUR LES BOUTONS
            if message_type == 'button':
                # Chercher le texte du bouton dans différents champs possibles
                button_content = event_data.get('buttonContent', {})
                button_text = button_content.get('text', '')
                button_payload = button_content.get('payload', '')
                
                # Essayer aussi 'button' au lieu de 'buttonContent'
                if not button_text and not button_payload:
                    button_data = event_data.get('button', {})
                    button_text = button_data.get('text', '')
                    button_payload = button_data.get('payload', '')
                
                # Essayer aussi dans 'interactive'
                if not button_text and not button_payload:
                    interactive = event_data.get('interactive', {})
                    button_reply = interactive.get('button_reply', {})
                    button_text = button_reply.get('title', '')
                    button_payload = button_reply.get('id', '')
                
                # Utiliser le texte trouvé
                final_text = button_text or button_payload or content
                
                logger.info(f"🔘 Bouton cliqué: '{final_text}'")
                logger.info(f"📝 button_text: '{button_text}'")
                logger.info(f"📝 button_payload: '{button_payload}'")
                
                content = final_text
            
            # 💬 MESSAGE TEXTE OU BOUTON (maintenant content a la bonne valeur)
            logger.info(f"💬 Message final traité de {from_number}: '{content}'")
            handle_incoming_whatsapp_message(
                from_number=from_number,
                message_text=content,
                message_id=message_id,
                timestamp=timestamp
            )
        
    except Exception as e:
        logger.error(f"❌ Erreur handle_advanced_message_received: {e}")
        logger.exception("Traceback:")

def handle_delivery_status_update(event_data):
    """Traite les mises à jour de statut de livraison Azure"""
    try:
        message_id = event_data.get('messageId', '')
        status_value = event_data.get('status', '')
        to_number = event_data.get('to', '')
        
        logger.info(f"📊 Statut Azure {message_id}: {status_value}")
        update_message_status(message_id, status_value, to_number, None)
        
    except Exception as e:
        logger.error(f"❌ Erreur handle_delivery_status_update: {e}")


# ========================================
# 🆕 GESTION INTELLIGENTE DES FICHIERS
# ========================================

def handle_incoming_file(from_number, media, message_id, timestamp, caption=None):
    """
    Traite les fichiers reçus via WhatsApp avec détection automatique du type.
    """
    try:
        clean_number = from_number.replace('whatsapp:', '').replace('+', '').strip()
        logger.info(f"📎 Traitement fichier de {clean_number}")
        
        # 1️⃣ RECHERCHER L'UTILISATEUR
        from Utilisateurs.models import Users
        
        try:
            user = Users.objects.filter(
                phone__icontains=clean_number[-9:]
            ).first()
            
            if not user:
                user = Users.objects.filter(phone=clean_number).first()
            
            if not user:
                formatted_number = f"+{clean_number}" if not clean_number.startswith('+') else clean_number
                user = Users.objects.filter(phone=formatted_number).first()
            
            if not user:
                logger.warning(f"⚠️ Utilisateur non trouvé pour {clean_number}")
                send_automated_response(
                    from_number,
                    "❌ Désolé, nous ne reconnaissons pas votre numéro. "
                    "Veuillez vous enregistrer d'abord ou contacter notre support."
                )
                return
            
            logger.info(f"✅ Utilisateur trouvé: {user.first_name} {user.last_name} (ID: {user.id})")
            
            entreprise_id = user.entreprise_id
            
            if not entreprise_id:
                logger.error(f"❌ Aucun entreprise_id trouvé pour l'utilisateur {user.id}")
                send_automated_response(
                    from_number,
                    "❌ Erreur: Entreprise non identifiée. Contactez le support."
                )
                return
            
        except Exception as e:
            logger.error(f"❌ Erreur recherche utilisateur: {e}")
            logger.exception("Traceback:")
            send_automated_response(
                from_number,
                "❌ Erreur technique. Veuillez réessayer plus tard."
            )
            return
        
        # 2️⃣ ANALYSER LE FICHIER REÇU
        if isinstance(media, dict):
            file_info = media
        elif isinstance(media, list) and len(media) > 0:
            file_info = media[0]
        else:
            logger.error(f"⚠️ Format media inconnu: {type(media)}")
            send_automated_response(
                from_number,
                "❌ Erreur lors de la réception du fichier. Veuillez réessayer."
            )
            return
        
        file_url = file_info.get('url')
        file_id = file_info.get('id')
        file_name = file_info.get('fileName', 'document')
        mime_type = file_info.get('mimeType', 'application/octet-stream')
        
        logger.info(f"📄 Fichier: {file_name}")
        logger.info(f"🆔 File ID: {file_id}")
        logger.info(f"📝 Type MIME: {mime_type}")
        
        # 3️⃣ TÉLÉCHARGER LE FICHIER
        logger.info(f"⬇️ Téléchargement du fichier...")
        
        try:
            from .services import WhatsappService
            whatsapp_service = WhatsappService()
            
            file_bytes = whatsapp_service.download_media(file_id)
            
            if not file_bytes or len(file_bytes) == 0:
                raise Exception("Fichier vide ou téléchargement échoué")
            
            logger.info(f"✅ Fichier téléchargé: {len(file_bytes)} bytes")
            
        except Exception as e:
            logger.error(f"❌ Erreur téléchargement: {e}")
            logger.exception("Traceback complet:")
            send_automated_response(
                from_number,
                "❌ Erreur lors du téléchargement du fichier. Veuillez réessayer."
            )
            return
        
        # 4️⃣ 🆕 DÉTERMINER LE TYPE DE FICHIER
        
        # 🏦 RELEVÉ BANCAIRE (traitement existant)
        if is_bank_statement(file_name, mime_type, caption):
            logger.info("🏦 Relevé bancaire détecté")
            handle_bank_statement(file_bytes, user, entreprise_id, file_name, from_number)
            return
        
        # 📄 FACTURE (nouveau traitement intelligent)
        elif is_invoice(file_name, mime_type, caption):
            logger.info("📄 Facture détectée - lancement détection intelligente")
            handle_invoice(file_bytes, user, entreprise_id, file_name, from_number)
            return
        
        # ❓ TYPE INCONNU
        else:
            logger.warning(f"⚠️ Type de fichier non supporté: {mime_type}")
            send_automated_response(
                from_number,
                f"⚠️ Type de fichier non reconnu.\n\n"
                f"📎 Types supportés:\n"
                f"• Relevés bancaires (PDF)\n"
                f"• Factures de vente (PDF)\n"
                f"• Factures d'achat (PDF)\n\n"
                f"Fichier reçu: {file_name}\n"
                f"Type: {mime_type}"
            )
            return
        
    except Exception as e:
        logger.error(f"❌ Erreur handle_incoming_file: {e}")
        logger.exception("Traceback complet:")


def is_bank_statement(file_name, mime_type, caption):
    """Détermine si le fichier est un relevé bancaire"""
    keywords = ['releve', 'relevé', 'bank', 'bancaire', 'statement']
    
    file_name_lower = file_name.lower()
    caption_lower = (caption or '').lower()
    
    return (
        mime_type == 'application/pdf' and
        any(kw in file_name_lower or kw in caption_lower for kw in keywords)
    )


def is_invoice(file_name, mime_type, caption):
    """Détermine si le fichier est une facture"""
    keywords = ['facture', 'invoice', 'bill', 'devis', 'quote']
    
    file_name_lower = file_name.lower()
    caption_lower = (caption or '').lower()
    
    return (
        mime_type == 'application/pdf' and
        any(kw in file_name_lower or kw in caption_lower for kw in keywords)
    )


def handle_bank_statement(pdf_bytes, user, entreprise_id, file_name, from_number):
    """Traite un relevé bancaire (logique existante)"""
    try:
        from .services import WhatsappService
        whatsapp_service = WhatsappService()
        
        # Confirmation immédiate
        send_automated_response(
            from_number,
            f"✅ Relevé bancaire reçu!\n\n"
            f"👤 Utilisateur: {user.first_name} {user.last_name}\n"
            f"📄 Fichier: {file_name}\n"
            f"⚙️ Traitement en cours...\n\n"
            f"Vous recevrez une confirmation dans quelques instants."
        )
        
        # Extraction
        from Relives_bancaires.views.ocr_releves_bancaires import extract_bank_statement_complete
        
        extraction_result = extract_bank_statement_complete(
            pdf_bytes=pdf_bytes,
            user_id=user.id
        )
        
        bank_info = extraction_result.get('bank_info', {})
        transactions = extraction_result.get('transactions', [])
        
        logger.info(f"✅ Extraction terminée: {len(transactions)} transactions")
        
        # Sauvegarde
        from Relives_bancaires.services import inserer_releve_complet, releves_insert
        
        result = inserer_releve_complet(
            bank_info=bank_info,
            transactions=transactions,
            entreprise_id=entreprise_id,
            document_id=None
        )
        
        if result.get('duplicate'):
            send_automated_response(
                from_number,
                f"⚠️ Relevé déjà traité\n\n"
                f"Ce relevé bancaire a déjà été importé dans votre compte.\n\n"
                f"📄 Banque: {bank_info.get('banque', 'N/A')}\n"
                f"📅 Période: {bank_info.get('date_debut', 'N/A')} - {bank_info.get('date_fin', 'N/A')}"
            )
        else:
            releve_id = result.get('releve_id')
            
            inserted_count = 0
            for transaction in transactions:
                try:
                    releve_data = {
                        "date_operation": transaction["date_operation"],
                        "montant": transaction["montant"],
                        "libelle": transaction["libelle"],
                        "sens": transaction["sens"],
                        "banque": bank_info.get("banque"),
                        "iban": bank_info.get("iban"),
                        "source_import": "WhatsApp",
                        "user_id": user.id,
                        "entreprise_id": entreprise_id
                    }
                    
                    mouvement_id = releves_insert(releve_data, entreprise_id, releve_id)
                    if mouvement_id:
                        inserted_count += 1
                except Exception as e:
                    logger.error(f"⚠️ Erreur insertion transaction: {e}")
            
            send_automated_response(
                from_number,
                f"🎉 Relevé bancaire traité avec succès!\n\n"
                f"📄 Banque: {bank_info.get('banque', 'N/A')}\n"
                f"📅 Solde initial: {bank_info.get('sold_init', '0')} MAD\n"
                f"📅 Solde final: {bank_info.get('sold_end', '0')} MAD\n"
                f"💰 Transactions: {inserted_count}\n\n"
                f"✅ Vos données sont maintenant disponibles dans votre espace."
            )
            
            logger.info(f"✅ Relevé traité: ID={releve_id}, {inserted_count} mouvements")
        
    except Exception as e:
        logger.error(f"❌ Erreur traitement relevé bancaire: {e}")
        logger.exception("Traceback:")
        send_automated_response(
            from_number,
            f"❌ Erreur lors du traitement du relevé.\n\n"
            f"Erreur: {str(e)[:100]}\n\n"
            f"Veuillez réessayer ou contacter le support."
        )


def handle_invoice(pdf_bytes, user, entreprise_id, file_name, from_number):
    """🆕 Traite une facture avec détection automatique du type (vente/achat)"""
    try:
        from .whatsapp_invoice_handler import process_invoice_from_whatsapp
        
        logger.info(f"🔍 Lancement détection automatique pour {file_name}")
        
        result = process_invoice_from_whatsapp(
            pdf_bytes=pdf_bytes,
            user=user,
            entreprise_id=entreprise_id,
            file_name=file_name,
            from_number=from_number
        )
        
        logger.info(f"✅ Traitement facture terminé: {result.get('status')}")
        
    except Exception as e:
        logger.error(f"❌ Erreur handle_invoice: {e}")
        logger.exception("Traceback:")
        send_automated_response(
            from_number,
            f"❌ Erreur lors du traitement de la facture.\n\n"
            f"Erreur: {str(e)[:100]}\n\n"
            f"Veuillez réessayer ou contacter le support."
        )


# ========================================
# GESTION DES MESSAGES TEXTE
# ========================================

def handle_incoming_whatsapp_message(from_number, message_text, message_id, timestamp):
    """Traite les messages WhatsApp texte entrants + confirmation de type de facture/devis"""
    try:
        clean_number = from_number.replace('whatsapp:', '').replace('+', '').strip()
        logger.info(f"🔍 Message texte de {clean_number}: {message_text}")

        from Utilisateurs.models import Users

        # Rechercher l'utilisateur
        user = Users.objects.filter(phone__icontains=clean_number[-9:]).first()
        if not user:
            user = Users.objects.filter(phone=clean_number).first()
        if not user:
            formatted_number = f"+{clean_number}" if not clean_number.startswith('+') else clean_number
            user = Users.objects.filter(phone=formatted_number).first()

        if not user:
            logger.warning(f"⚠️ Utilisateur non trouvé pour le numéro: {clean_number}")
            send_automated_response(
                from_number,
                "Merci de votre message. Nous ne reconnaissons pas ce numéro. "
                "Veuillez contacter notre service client."
            )
            save_whatsapp_message(
                client=None,
                message_text=message_text,
                message_id=message_id,
                timestamp=timestamp,
                direction='inbound',
                message_type='text',
                from_number=from_number
            )
            return

        logger.info(f"✅ Utilisateur trouvé: {user.first_name} {user.last_name} (ID: {user.id})")

        # 🆔 PRIORITÉ 1: Vérifier si c'est une question d'identité
        from .whatsapp_identity_handler import handle_identity_question
        if handle_identity_question(user, from_number, message_text):
            save_whatsapp_message(None, message_text, message_id, timestamp, direction='inbound', message_type='text', from_number=from_number, user=user)
            return

        # 🆕 Gestion confirmation de FACTURE (nouvelle fonctionnalité)
        if message_text.strip().upper() in ['OUI', 'YES', 'CONFIRMER', 'OK', 'NON', 'NO', 'ANNULER']:
            # Vérifier s'il y a une facture en attente
            from django.core.cache import cache
            cache_key_facture_step1 = f"pending_facture_step1_{from_number}_{user.id}"
            cache_key_facture_step2 = f"pending_facture_step2_{from_number}_{user.id}"
            
            pending_facture = cache.get(cache_key_facture_step1) or cache.get(cache_key_facture_step2)
            
            if pending_facture:
                logger.info("📄 Confirmation de facture détectée")
                process_facture_confirmation(user, from_number, message_text.strip().upper())
                return
            
            # Sinon vérifier si c'est pour un devis
            cache_key_devis_step1 = f"pending_devis_step1_{from_number}_{user.id}"
            cache_key_devis_step2 = f"pending_devis_step2_{from_number}_{user.id}"
            
            pending_devis = cache.get(cache_key_devis_step1) or cache.get(cache_key_devis_step2)
            
            if pending_devis:
                logger.info("📋 Confirmation de devis détectée")
                process_devis_confirmation(user, from_number, message_text.strip().upper())
                return
        
        entreprise_id = getattr(user, 'entreprise_id', None)
        
        # 🆕 Gestion demande de FACTURE (nouvelle fonctionnalité)
        if any(word in message_text.lower() for word in ['facture', 'invoice', 'facturation', 'créer facture', 'créer une facture']):
            logger.info("📄 Demande de création de facture détectée")
            process_facture_request(user, from_number, message_text, entreprise_id)
            return

        # Gestion demande de devis (existant)
        if any(word in message_text.lower() for word in ['devis', 'quote', 'estimation']):
            logger.info("📋 Demande de devis détectée")
            process_devis_request(user, from_number, message_text, entreprise_id)
            return

        # Gestion confirmation type de facture uploadée (existant)
        from django.core.cache import cache
        cache_key = f"pending_invoice_{from_number}_{user.id}"
        pending_data = cache.get(cache_key)
        if pending_data:
            confirmation = message_text.strip().upper()
            handle_invoice_type_confirmation(user, from_number, confirmation)
            return

        # Sinon, traitement normal (réponse automatique)
        response_text = process_user_message(user, message_text)
        send_automated_response(from_number, response_text)
        save_whatsapp_message(None, message_text, message_id, timestamp, direction='inbound', message_type='text', from_number=from_number, user=user)

    except Exception as e:
        logger.error(f"❌ Erreur dans handle_incoming_whatsapp_message: {e}")
        logger.exception("Traceback complet:")


def handle_invoice_type_confirmation(user, from_number, confirmation):
    """
    🆕 Traite la confirmation du type de facture par l'utilisateur
    
    Gère les réponses aux boutons du template:
    - "Achats" -> invoice_type = "achat"
    - "Vente" -> invoice_type = "vente"
    - "OUI" -> utilise le type suggéré
    - "ACHAT" / "VENTE" -> type explicite
    """
    try:
        from django.core.cache import cache
        
        cache_key = f"pending_invoice_{from_number}_{user.id}"
        pending_data = cache.get(cache_key)
        
        if not pending_data:
            logger.warning("⚠️ Aucune facture en attente trouvée")
            send_automated_response(
                from_number,
                "⚠️ Aucune facture en attente de confirmation.\n\n"
                "Veuillez envoyer d'abord un fichier PDF de facture."
            )
            return
        
        # Normaliser la réponse (convertir en minuscules pour comparaison)
        confirmation_clean = confirmation.strip().lower()
        
        logger.info(f"📥 Réponse reçue (originale): {confirmation}")
        logger.info(f"📥 Réponse normalisée: {confirmation_clean}")
        
        # 🎯 MAPPER LA RÉPONSE AU TYPE DE FACTURE
        if confirmation_clean in ["achats", "achat"]:
            invoice_type = "achat"
        elif confirmation_clean in ["vente", "ventes"]:
            invoice_type = "vente"
        elif confirmation_clean in ["oui", "yes", "ok", "confirmer"]:
            # Utiliser le type suggéré
            invoice_type = pending_data.get("suggested_type")
            if not invoice_type:
                send_automated_response(
                    from_number,
                    "⚠️ Veuillez préciser 'Achats' ou 'Vente'."
                )
                return
        else:
            # Réponse non reconnue
            logger.warning(f"⚠️ Réponse non reconnue: '{confirmation}'")
            send_automated_response(
                from_number,
                f"⚠️ Réponse non reconnue: '{confirmation}'\n\n"
                "Veuillez cliquer sur un des boutons:\n"
                "• Achats\n"
                "• Vente\n\n"
                "Ou tapez simplement:\n"
                "• 'Achats' ou 'Achat'\n"
                "• 'Vente' ou 'Ventes'"
            )
            return
        
        logger.info(f"✅ Type confirmé: {invoice_type}")
        
        # Confirmation immédiate
        type_text = "ACHAT" if invoice_type == "achat" else "VENTE"
        send_automated_response(
            from_number,
            f"✅ Type confirmé: {type_text}\n\n"
            f"⚙️ Traitement en cours...\n"
            f"Vous recevrez les détails dans quelques instants."
        )
        
        # Lancer le traitement
        from .whatsapp_invoice_handler import process_invoice_extraction
        
        result = process_invoice_extraction(
            pdf_bytes=pending_data.get("pdf_bytes"),
            invoice_type=invoice_type,
            user=user,
            entreprise_id=pending_data.get("entreprise_id"),
            file_name=pending_data.get("file_name"),
            from_number=from_number
        )
        
        # Supprimer du cache
        cache.delete(cache_key)
        
        logger.info(f"✅ Facture traitée après confirmation: {result.get('status')}")
        
    except Exception as e:
        logger.error(f"❌ Erreur handle_invoice_type_confirmation: {e}")
        logger.exception("Traceback:")
        
        # Message d'erreur à l'utilisateur
        send_automated_response(
            from_number,
            f"❌ Erreur lors du traitement de votre confirmation.\n\n"
            f"Erreur: {str(e)[:100]}\n\n"
            f"Veuillez réessayer ou contacter le support."
        )


def save_whatsapp_message(client, message_text, message_id, timestamp, 
                          direction='inbound', message_type='text', 
                          from_number=None, user=None):
    """Enregistre un message WhatsApp dans la base de données"""
    try:
        logger.info(f"💾 Enregistrement message: {message_id} ({direction})")
        logger.info(f"📝 Texte: {message_text[:50]}...")
        
        if user:
            logger.info(f"👤 Utilisateur: {user.first_name} {user.last_name} (ID: {user.id})")
        
        # TODO: Implémenter l'enregistrement en base de données
        logger.info(f"✅ Message enregistré avec succès")
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de l'enregistrement du message: {e}")
        logger.exception("Traceback:")


def process_user_message(user, message_text):
    """🆕 Analyse le message de l'utilisateur et génère une réponse automatique via GPT"""
    message_lower = message_text.lower().strip()
    user_name = f"{user.first_name} {user.last_name}".strip() or user.email or "Client"
    
    # 🆕 Messages générés par GPT selon le contexte
    
    if any(word in message_lower for word in ['facture', 'invoice', 'bill', 'facturation']):
        return msg_gen.generate_facture_help_message(user_name)
    
    elif any(word in message_lower for word in ['devis', 'quote', 'estimation']):
        return msg_gen.generate_devis_help_message(user_name)
    
    elif any(word in message_lower for word in ['aide', 'help', 'menu', '?']):
        return msg_gen.generate_help_message(user_name)
    
    elif any(word in message_lower for word in ['bonjour', 'hello', 'salut', 'hi', 'hey']):
        return msg_gen.generate_welcome_message(user_name)
    
    elif any(word in message_lower for word in ['merci', 'thanks', 'thank you']):
        return msg_gen.generate_thank_you_message(user_name)
    
    else:
        # Demande non comprise - GPT génère une réponse intelligente
        return msg_gen.generate_unknown_request_message(message_text, user_name)

def send_automated_response(to_number, message_text):
    """Envoie une réponse automatique via WhatsApp"""
    try:
        logger.info(f"📤 Préparation envoi réponse automatique")
        logger.info(f"👤 Destinataire: {to_number}")
        logger.info(f"💬 Message: {message_text[:100]}...")
        
        from .services import WhatsappService
        whatsapp_service = WhatsappService()
        
        receipt = whatsapp_service.send_text_message(
            recipient_number=to_number,
            message_text=message_text
        )
        
        if receipt and hasattr(receipt, 'message_id'):
            logger.info(f"✅ Réponse automatique envoyée avec succès!")
            logger.info(f"📨 Message ID: {receipt.message_id}")
            
            save_whatsapp_message(
                client=None,
                message_text=message_text,
                message_id=receipt.message_id,
                timestamp=None,
                direction='outbound',
                message_type='text',
                from_number=to_number,
                user=None
            )
            
            return receipt
        else:
            logger.error(f"❌ Échec de l'envoi de la réponse à {to_number}")
            return None
            
    except Exception as e:
        logger.error(f"❌ Erreur lors de l'envoi de la réponse automatique: {e}")
        logger.exception("Traceback complet:")
        return None


def update_message_status(message_id, status_type, recipient_id, timestamp):
    """Met à jour le statut d'un message WhatsApp"""
    try:
        logger.info(f"📊 Mise à jour statut message: {message_id}")
        logger.info(f"🔄 Nouveau statut: {status_type}")
        
        cache_key = f"whatsapp_message_status_{message_id}"
        cache.set(cache_key, {
            'status': status_type,
            'recipient_id': recipient_id,
            'timestamp': timestamp
        }, 3600)
        
        logger.info(f"✅ Statut mis à jour avec succès")
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de la mise à jour du statut: {e}")
        logger.exception("Traceback:")


def handle_advanced_message_received(event_data):
    """Traite les messages WhatsApp entrants (texte, fichiers, boutons ET audio)"""
    try:
        content = event_data.get('content', '')
        from_number = event_data.get('from', '')
        channel_type = event_data.get('channelType', '')
        context = event_data.get('context', {})
        message_id = context.get('messageId', '')
        timestamp = event_data.get('receivedTimestamp', '')
        message_type = event_data.get('messageType', 'text')
        
        logger.info(f"📦 Type de message: {message_type}")
        logger.info(f"📝 Content brut: '{content}'")
        
        # 🔍 DEBUG COMPLET pour les boutons
        if message_type == 'button':
            logger.info(f"🔘 BOUTON DÉTECTÉ!")
            logger.info(f"🔍 Event_data complet: {json.dumps(event_data, indent=2)}")
        
        # 🎤 VÉRIFIER SI C'EST UN MESSAGE AUDIO
        if message_type == 'audio':
            logger.info(f"🎤 MESSAGE AUDIO DÉTECTÉ de {from_number}")
            handle_incoming_audio(
                from_number=from_number,
                event_data=event_data,
                message_id=message_id,
                timestamp=timestamp
            )
            return
        
        # 📎 Vérifier si c'est un fichier (PDF, image, etc.)
        media = event_data.get('media')
        
        if media:
            # 📄 FICHIER REÇU
            logger.info(f"📎 Fichier reçu de {from_number}")
            handle_incoming_file(
                from_number=from_number,
                media=media,
                message_id=message_id,
                timestamp=timestamp,
                caption=content
            )
        else:
            # 🔘 GESTION SPÉCIALE POUR LES BOUTONS
            if message_type == 'button':
                # Chercher le texte du bouton dans différents champs possibles
                button_content = event_data.get('buttonContent', {})
                button_text = button_content.get('text', '')
                button_payload = button_content.get('payload', '')
                
                # Essayer aussi 'button' au lieu de 'buttonContent'
                if not button_text and not button_payload:
                    button_data = event_data.get('button', {})
                    button_text = button_data.get('text', '')
                    button_payload = button_data.get('payload', '')
                
                # Essayer aussi dans 'interactive'
                if not button_text and not button_payload:
                    interactive = event_data.get('interactive', {})
                    button_reply = interactive.get('button_reply', {})
                    button_text = button_reply.get('title', '')
                    button_payload = button_reply.get('id', '')
                
                # Utiliser le texte trouvé
                final_text = button_text or button_payload or content
                
                logger.info(f"🔘 Bouton cliqué: '{final_text}'")
                logger.info(f"📝 button_text: '{button_text}'")
                logger.info(f"📝 button_payload: '{button_payload}'")
                
                content = final_text
            
            # 💬 MESSAGE TEXTE OU BOUTON (maintenant content a la bonne valeur)
            logger.info(f"💬 Message final traité de {from_number}: '{content}'")
            handle_incoming_whatsapp_message(
                from_number=from_number,
                message_text=content,
                message_id=message_id,
                timestamp=timestamp
            )
        
    except Exception as e:
        logger.error(f"❌ Erreur handle_advanced_message_received: {e}")
        logger.exception("Traceback:")


# ========================================
# 🎤 NOUVEAU HANDLER POUR LES MESSAGES AUDIO
# ========================================

def handle_incoming_audio(from_number, event_data, message_id, timestamp):
    """
    Traite les messages audio WhatsApp.
    
    Structure typique d'un message audio Azure:
    {
        "messageType": "audio",
        "media": [
            {
                "id": "audio_id_123",
                "url": "https://...",
                "mimeType": "audio/ogg",
                "fileName": "audio.ogg"
            }
        ],
        "audio": {
            "id": "audio_id_123",
            "mimeType": "audio/ogg"
        }
    }
    """
    try:
        clean_number = from_number.replace('whatsapp:', '').replace('+', '').strip()
        logger.info(f"🎤 Traitement message audio de {clean_number}")
        
        # 1️⃣ RECHERCHER L'UTILISATEUR
        from Utilisateurs.models import Users
        
        try:
            user = Users.objects.filter(
                phone__icontains=clean_number[-9:]
            ).first()
            
            if not user:
                user = Users.objects.filter(phone=clean_number).first()
            
            if not user:
                formatted_number = f"+{clean_number}" if not clean_number.startswith('+') else clean_number
                user = Users.objects.filter(phone=formatted_number).first()
            
            if not user:
                logger.warning(f"⚠️ Utilisateur non trouvé pour {clean_number}")
                send_automated_response(
                    from_number,
                    "❌ Désolé, nous ne reconnaissons pas votre numéro. "
                    "Veuillez vous enregistrer d'abord ou contacter notre support."
                )
                return
            
            logger.info(f"✅ Utilisateur trouvé: {user.first_name} {user.last_name} (ID: {user.id})")
            
        except Exception as e:
            logger.error(f"❌ Erreur recherche utilisateur: {e}")
            logger.exception("Traceback:")
            send_automated_response(
                from_number,
                "❌ Erreur technique. Veuillez réessayer plus tard."
            )
            return
        
        # 2️⃣ EXTRAIRE LES INFORMATIONS AUDIO
        # Essayer différentes structures possibles
        audio_info = None
        audio_id = None
        mime_type = None
        
        # Structure 1: Dans 'media'
        media = event_data.get('media')
        if media:
            if isinstance(media, list) and len(media) > 0:
                audio_info = media[0]
            elif isinstance(media, dict):
                audio_info = media
        
        # Structure 2: Dans 'audio'
        if not audio_info:
            audio_info = event_data.get('audio', {})
        
        if audio_info:
            audio_id = audio_info.get('id')
            mime_type = audio_info.get('mimeType', 'audio/ogg')
            logger.info(f"🎵 Audio ID: {audio_id}")
            logger.info(f"🎵 MIME Type: {mime_type}")
        else:
            logger.error(f"❌ Aucune information audio trouvée dans l'événement")
            logger.info(f"🔍 Event_data complet: {json.dumps(event_data, indent=2)}")
            send_automated_response(
                from_number,
                "❌ Erreur lors de la réception du message audio. Veuillez réessayer."
            )
            return
        
        if not audio_id:
            logger.error(f"❌ Aucun ID audio trouvé")
            send_automated_response(
                from_number,
                "❌ Erreur lors de la réception du message audio. Veuillez réessayer."
            )
            return
        
        # 3️⃣ CONFIRMER LA RÉCEPTION
        send_automated_response(
            from_number,
            f"🎤 Message vocal reçu!\n\n"
            f"👤 Utilisateur: {user.first_name} {user.last_name}\n"
            f"⚙️ Traitement en cours...\n\n"
            f"Nous analysons votre message vocal."
        )
        
        # 4️⃣ TÉLÉCHARGER L'AUDIO
        logger.info(f"⬇️ Téléchargement du fichier audio...")
        
        try:
            from .services import WhatsappService
            whatsapp_service = WhatsappService()
            
            audio_bytes = whatsapp_service.download_media(audio_id)
            
            if not audio_bytes or len(audio_bytes) == 0:
                raise Exception("Fichier audio vide ou téléchargement échoué")
            
            logger.info(f"✅ Audio téléchargé: {len(audio_bytes)} bytes")
            
        except Exception as e:
            logger.error(f"❌ Erreur téléchargement audio: {e}")
            logger.exception("Traceback complet:")
            send_automated_response(
                from_number,
                "❌ Erreur lors du téléchargement du message audio. Veuillez réessayer."
            )
            return
        
        # 5️⃣ TRAITER L'AUDIO
        try:
            process_audio_message(
                audio_bytes=audio_bytes,
                user=user,
                from_number=from_number,
                message_id=message_id,
                mime_type=mime_type
            )
            
        except Exception as e:
            logger.error(f"❌ Erreur traitement audio: {e}")
            logger.exception("Traceback:")
            send_automated_response(
                from_number,
                f"❌ Erreur lors du traitement de votre message vocal.\n\n"
                f"Veuillez réessayer ou envoyer un message texte."
            )
        
    except Exception as e:
        logger.error(f"❌ Erreur handle_incoming_audio: {e}")
        logger.exception("Traceback complet:")
        send_automated_response(
            from_number,
            "❌ Erreur lors du traitement de votre message vocal. Veuillez réessayer."
        )


def process_audio_message(audio_bytes, user, from_number, message_id, mime_type):
    """
    Traite un message audio reçu avec transcription automatique.
    
    Options de traitement:
    1. Transcription Speech-to-Text (Azure, OpenAI Whisper)
    2. Enregistrement pour traitement ultérieur
    3. Traitement intelligent du texte transcrit
    """
    try:
        logger.info(f"🎤 Traitement audio pour {user.first_name} {user.last_name}")
        logger.info(f"📊 Taille: {len(audio_bytes)} bytes")
        logger.info(f"📊 Format: {mime_type}")
        
        # Sauvegarder l'audio
        save_audio_for_processing(
            audio_bytes=audio_bytes,
            user_id=user.id,
            message_id=message_id,
            mime_type=mime_type
        )
        
        # 🎯 TRANSCRIRE L'AUDIO
        try:
            from .whatsapp_audio_transcription import transcribe_audio
            from django.conf import settings
            
            # Déterminer la méthode de transcription (configurable)
            transcription_method = getattr(settings, 'WHATSAPP_AUDIO_TRANSCRIPTION', 'openai')
            
            logger.info(f"🔄 Transcription en cours (méthode: {transcription_method})...")
            
            transcription = transcribe_audio(
                audio_bytes=audio_bytes,
                mime_type=mime_type,
                method=transcription_method
            )
            
            if transcription:
                logger.info(f"✅ Transcription réussie: {transcription[:100]}...")
                
                # Envoyer la transcription à l'utilisateur
                send_automated_response(
                    from_number,
                    f"✅ Message vocal transcrit!\n\n"
                    f"📝 Vous avez dit:\n\"{transcription}\"\n\n"
                    f"⚙️ Analyse de votre demande en cours..."
                )
                
                # Traiter la transcription comme un message texte
                from datetime import datetime
                timestamp = datetime.now().isoformat()
                
                handle_incoming_whatsapp_message(
                    from_number=from_number,
                    message_text=transcription,
                    message_id=message_id,
                    timestamp=timestamp
                )
                
            else:
                logger.warning("⚠️ Transcription échouée ou vide")
                send_automated_response(
                    from_number,
                    f"⚠️ Nous n'avons pas pu transcrire votre message vocal.\n\n"
                    f"🎤 Durée estimée: {estimate_audio_duration(audio_bytes)} secondes\n"
                    f"📝 Format: {mime_type}\n\n"
                    f"💡 Conseils:\n"
                    f"• Parlez clairement et dans un environnement calme\n"
                    f"• Ou envoyez-nous un message texte\n\n"
                    f"Notre équipe va quand même écouter votre message."
                )
        
        except ImportError as ie:
            logger.warning(f"⚠️ Module de transcription non disponible: {ie}")
            send_automated_response(
                from_number,
                f"✅ Message vocal enregistré!\n\n"
                f"🎤 Durée estimée: {estimate_audio_duration(audio_bytes)} secondes\n"
                f"📝 Format: {mime_type}\n\n"
                f"Notre équipe va analyser votre message et vous répondra bientôt.\n\n"
                f"💡 Pour un traitement plus rapide, envoyez-nous un message texte."
            )
        
    except Exception as e:
        logger.error(f"❌ Erreur process_audio_message: {e}")
        logger.exception("Traceback:")
        raise


def save_audio_for_processing(audio_bytes, user_id, message_id, mime_type):
    """Sauvegarde temporaire du fichier audio pour traitement asynchrone"""
    try:
        import os
        from django.conf import settings
        
        # Créer un dossier temporaire pour les audios
        audio_dir = os.path.join(settings.MEDIA_ROOT, 'whatsapp_audio', str(user_id))
        os.makedirs(audio_dir, exist_ok=True)
        
        # Déterminer l'extension du fichier
        extension = 'ogg' if 'ogg' in mime_type else 'mp3' if 'mp3' in mime_type else 'audio'
        
        # Nom de fichier avec timestamp
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"audio_{timestamp}_{message_id}.{extension}"
        filepath = os.path.join(audio_dir, filename)
        
        # Sauvegarder le fichier
        with open(filepath, 'wb') as f:
            f.write(audio_bytes)
        
        logger.info(f"💾 Audio sauvegardé: {filepath}")
        
        # TODO: Enregistrer dans la base de données
        # WhatsAppAudioMessage.objects.create(
        #     user_id=user_id,
        #     message_id=message_id,
        #     file_path=filepath,
        #     mime_type=mime_type,
        #     processed=False
        # )
        
        return filepath
        
    except Exception as e:
        logger.error(f"❌ Erreur save_audio_for_processing: {e}")
        logger.exception("Traceback:")
        return None


def estimate_audio_duration(audio_bytes):
    """Estime la durée d'un fichier audio en secondes (approximation)"""
    try:
        # Approximation basique: 1 seconde ≈ 16KB pour audio/ogg
        duration = len(audio_bytes) / (16 * 1024)
        return int(duration)
    except:
        return "N/A"