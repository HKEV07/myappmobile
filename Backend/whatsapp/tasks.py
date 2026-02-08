# whatsapp/tasks.py
from celery import shared_task
from django.core.cache import cache
import traceback
import time
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, name='whatsapp.tasks.send_whatsapp_pdf_task')
def send_whatsapp_pdf_task(self, to_number, invoice_number, client_name, pdf_url):
    """
    Tâche Celery pour envoyer un PDF via WhatsApp de manière asynchrone
    """
    cache_key = f"whatsapp_send_status_{invoice_number}_{int(time.time())}"
    print(f"Cache key for WhatsApp PDF task: {cache_key}")

    try:
        logger.info(f"📧 Démarrage envoi WhatsApp pour {invoice_number}")
        
        # ⭐ METTRE À JOUR LE CACHE - DÉMARRAGE
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': 'Préparation de l\'envoi WhatsApp...',
            'task_id': self.request.id,
            'to_number': to_number,
            'invoice_number': invoice_number
        }, 600)
        
        # Importer le service WhatsApp
        from .services import WhatsappService
        
        # ⭐ METTRE À JOUR LE CACHE - ENVOI EN COURS
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': f'Envoi du message WhatsApp à {to_number}...',
            'task_id': self.request.id,
            'to_number': to_number,
            'invoice_number': invoice_number
        }, 600)
        
        # Initialiser le service et envoyer
        whatsapp_service = WhatsappService()
        receipt = whatsapp_service.send_invoice_pdf(
            recipient_number=to_number,
            customer_name=client_name or "Client",
            pdf_url=pdf_url,
            invoice_number=invoice_number
        )
        
        # Vérifier le résultat
        if receipt and hasattr(receipt, 'message_id') and receipt.message_id:
            logger.info(f"✅ WhatsApp envoyé avec succès. Message ID: {receipt.message_id}")
            
            # ⭐ METTRE À JOUR LE CACHE - SUCCÈS
            cache.set(cache_key, {
                'status': 'SUCCESS',
                'message': f'Message WhatsApp envoyé avec succès à {to_number}',
                'task_id': self.request.id,
                'message_id': receipt.message_id,
                'to_number': to_number,
                'invoice_number': invoice_number
            }, 600)
            
            return {
                'success': True,
                'message': 'WhatsApp message sent successfully',
                'message_id': receipt.message_id,
                'to_number': to_number,
                'invoice_number': invoice_number
            }
        else:
            raise Exception("Failed to send WhatsApp message. No message ID received.")
            
    except Exception as e:
        error_msg = str(e)
        logger.error(f"❌ Erreur lors de l'envoi WhatsApp: {error_msg}")
        traceback.print_exc()
        
        # ⭐ METTRE À JOUR LE CACHE - ERREUR
        cache.set(cache_key, {
            'status': 'FAILURE',
            'error': error_msg,
            'task_id': self.request.id,
            'to_number': to_number,
            'invoice_number': invoice_number
        }, 600)
        
        return {
            'success': False,
            'error': error_msg
        }


@shared_task(bind=True, name='whatsapp.tasks.send_whatsapp_quote_pdf_task')
def send_whatsapp_quote_pdf_task(self, to_number, quote_number, client_name, pdf_url):
    """
    Tâche Celery pour envoyer un devis par WhatsApp de manière asynchrone
    """
    cache_key = f"whatsapp_send_status_{quote_number}_{int(time.time())}"
    
    try:
        logger.info(f"📧 Démarrage envoi WhatsApp pour devis {quote_number}")
        
        # ⭐ METTRE À JOUR LE CACHE - DÉMARRAGE
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': 'Préparation de l\'envoi WhatsApp...',
            'task_id': self.request.id,
            'to_number': to_number,
            'quote_number': quote_number
        }, 600)
        
        # Importer le service WhatsApp
        from .services import WhatsappService
        
        # ⭐ METTRE À JOUR LE CACHE - ENVOI EN COURS
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': f'Envoi du message WhatsApp à {to_number}...',
            'task_id': self.request.id,
            'to_number': to_number,
            'quote_number': quote_number
        }, 600)
        
        # Initialiser le service et envoyer
        whatsapp_service = WhatsappService()
        receipt = whatsapp_service.send_invoice_pdf(  # Même méthode pour devis
            recipient_number=to_number,
            customer_name=client_name or "Client",
            pdf_url=pdf_url,
            invoice_number=quote_number  # Utilisé comme quote_number
        )
        
        # Vérifier le résultat
        if receipt and hasattr(receipt, 'message_id') and receipt.message_id:
            logger.info(f"✅ WhatsApp devis envoyé avec succès. Message ID: {receipt.message_id}")
            
            # ⭐ METTRE À JOUR LE CACHE - SUCCÈS
            cache.set(cache_key, {
                'status': 'SUCCESS',
                'message': f'Devis WhatsApp envoyé avec succès à {to_number}',
                'task_id': self.request.id,
                'message_id': receipt.message_id,
                'to_number': to_number,
                'quote_number': quote_number
            }, 600)
            
            return {
                'success': True,
                'message': 'WhatsApp quote sent successfully',
                'message_id': receipt.message_id,
                'to_number': to_number,
                'quote_number': quote_number
            }
        else:
            raise Exception("Failed to send WhatsApp quote. No message ID received.")
            
    except Exception as e:
        error_msg = str(e)
        logger.error(f"❌ Erreur lors de l'envoi WhatsApp devis: {error_msg}")
        traceback.print_exc()
        
        # ⭐ METTRE À JOUR LE CACHE - ERREUR
        cache.set(cache_key, {
            'status': 'FAILURE',
            'error': error_msg,
            'task_id': self.request.id,
            'to_number': to_number,
            'quote_number': quote_number
        }, 600)
        
        return {
            'success': False,
            'error': error_msg
        }