# ========================================
# whatsapp/services.py - VERSION CORRIGÉE
# ========================================

from azure.communication.messages import NotificationMessagesClient
from azure.communication.messages.models import (
    TextNotificationContent,
    TemplateNotificationContent,
    MessageTemplate,
    MessageTemplateText,
    MessageTemplateDocument,
    WhatsAppMessageTemplateBindings,
    WhatsAppMessageTemplateBindingsComponent,
    MessageTemplateValue,
)
from django.conf import settings
import logging
import os

logger = logging.getLogger(__name__)


class WhatsappService:
    def __init__(self):
        try:
            self.connection_string = settings.ACS_CONNECTION_STRING
            if not self.connection_string:
                raise ValueError("ACS_CONNECTION_STRING is not set.")
            self.client = NotificationMessagesClient.from_connection_string(
                self.connection_string
            )
            self.acs_phone_number = settings.ACS_PHONE_NUMBER
            logger.info(f"✅ WhatsappService initialisé: {self.acs_phone_number}")
            if not self.acs_phone_number:
                raise ValueError("ACS_PHONE_NUMBER is not set.")
            self.acs_channel_id = settings.ACS_CHANNEL_ID
            if not self.acs_channel_id:
                raise ValueError("ACS_CHANNEL_ID is not set.")

        except (AttributeError, ValueError) as e:
            logger.error(f"❌ Configuration Azure incorrecte: {e}")
            raise

    def send_text_message(self, recipient_number: str, message_text: str):
        """Envoie un message texte libre."""
        try:
            clean_number = recipient_number.replace('whatsapp:', '').strip()
            if not clean_number.startswith('+'):
                clean_number = '+' + clean_number
            
            logger.info(f"📤 Envoi message texte à {clean_number}")
            logger.info(f"📝 Message: {message_text[:100]}...")
            logger.info(f"🔑 Channel ID: {self.acs_channel_id}")
            logger.info(f"📞 Destinataire formaté: {clean_number}")
            
            text_content = TextNotificationContent(
                channel_registration_id=self.acs_channel_id,
                to=[clean_number],
                content=message_text
            )
            
            logger.info(f"🔄 Appel Azure ACS pour envoyer le message...")
            send_message_result = self.client.send(text_content)
            
            if send_message_result.receipts:
                receipt = send_message_result.receipts[0]
                logger.info(f"✅ Message texte envoyé avec succès!")
                logger.info(f"📨 Message ID: {receipt.message_id}")
                return receipt
            else:
                logger.error(f"❌ Pas de reçu d'Azure ACS")
                return None
            
        except Exception as e:
            logger.error(f"❌ Échec envoi message texte: {e}")
            logger.error(f"💡 Vérifiez que {clean_number} est autorisé dans Azure ACS")
            logger.exception("Traceback complet:")
            return None
        
    def send_invoice_type_confirmation_template(self, recipient_number: str, user_name: str):
        """
        🆕 Envoie le template de confirmation du type de facture avec boutons interactifs.
        
        Template: cancellation_confirmation
        Language: en_US
        Body: Bonjour {{1}}, ... (avec 1 variable = prénom)
        Buttons: "Achats" | "Vente"
        
        Args:
            recipient_number: Numéro du destinataire
            user_name: Nom de l'utilisateur (variable {{1}} dans le template)
            
        Returns:
            Receipt object si succès, None si échec
        """
        try:
            clean_number = recipient_number.replace('whatsapp:', '').strip()
            if not clean_number.startswith('+'):
                clean_number = '+' + clean_number
            
            logger.info(f"📤 Envoi template confirmation type facture à {clean_number}")
            logger.info(f"👤 Nom utilisateur: {user_name}")
            
            # 🎯 STRUCTURE CORRECTE pour le template cancellation_confirmation
            # Template a 1 variable: {{1}} = user_name
            
            template_values = [
                MessageTemplateText(name="1", text=user_name)
            ]

            # Bindings pour indiquer que la variable est dans le body
            template_bindings = WhatsAppMessageTemplateBindings(
                body=[
                    WhatsAppMessageTemplateBindingsComponent(ref_value="1")
                ]
            )

            # Création du template (utilisez template_values, pas values)
            message_template = MessageTemplate(
                name="cancellation_confirmation",
                language="en_US",
                template_values=template_values,
                bindings=template_bindings
            )

            # Contenu du message
            template_content = TemplateNotificationContent(
                channel_registration_id=self.acs_channel_id,
                to=[clean_number],
                template=message_template
            )

            logger.info(f"🔍 Envoi template avec variable: {{1}} = '{user_name}'")
            
            send_message_result = self.client.send(template_content)
            receipt = send_message_result.receipts[0]
            
            logger.info(f"✅ Template confirmation envoyé - ID: {receipt.message_id}")
            logger.info(f"📨 Message ID: {receipt.message_id}")
            logger.info(f"👤 Destinataire: {receipt.to}")
            
            return receipt
            
        except Exception as e:
            logger.error(f"❌ Échec envoi template confirmation: {e}")
            logger.exception("Traceback:")
            return None

    def send_template_message(self, phone_number: str, template_name: str, 
                            template_language: str, variables: list):
        """
        ✅ CORRECTION MAJEURE: Pour les boutons URL dynamiques WhatsApp via Azure
        
        Args:
            phone_number: Numéro du destinataire
            template_name: Nom du template (ex: "consulter_le_site_web")
            template_language: Code langue (ex: "en_US")
            variables: [comptable_name, entreprise_name, token]
                      - variables[0] → Body {{1}}
                      - variables[1] → Body {{2}}
                      - variables[2] → Button URL {{1}} (juste le token, pas l'URL complète)
        
        IMPORTANT: Pour un bouton URL dynamique dans WhatsApp:
        - L'URL de base est définie dans le template Meta
        - On passe UNIQUEMENT la partie variable (le token) dans variables[2]
        - Azure/Meta concatènent automatiquement: URL_base + token
        """
        try:
            clean_number = phone_number.replace('whatsapp:', '').strip()
            if not clean_number.startswith('+'):
                clean_number = '+' + clean_number
            
            logger.info(f"📤 Envoi template '{template_name}' à {clean_number}")
            logger.info(f"🌐 Langue: {template_language}")
            logger.info(f"📋 Variables ({len(variables)}):")
            logger.info(f"   [0] Body {{{{1}}}} (comptable_name): {variables[0][:30]}...")
            logger.info(f"   [1] Body {{{{2}}}} (entreprise_name): {variables[1][:30]}...")
            logger.info(f"   [2] Button {{{{1}}}} (token): {variables[2][:30]}...")
            
            from datetime import datetime
            import json
            import requests
            import hashlib
            import hmac
            import base64
            import uuid
            
            # ── 🔥 FORMAT CORRECT AZURE ACS POUR BOUTON URL DYNAMIQUE ──
            # Azure Communication Services exige un format hybride:
            # 1. Déclarer la variable dans "values" avec name="3"
            # 2. Dans "button", utiliser "parameters" avec "refValue" à l'intérieur
            # C'est différent du SDK standard WhatsApp - c'est spécifique à Azure ACS
            
            payload = {
                "channelRegistrationId": self.acs_channel_id,
                "to": [clean_number],
                "kind": "template",
                "template": {
                    "name": template_name,
                    "language": template_language,
                    "values": [
                        {"kind": "text", "name": "1", "text": variables[0]},
                        {"kind": "text", "name": "2", "text": variables[1]},
                        {"kind": "text", "name": "3", "text": variables[2]}
                    ],
                    "bindings": {
                        "kind": "whatsApp",
                        "body": [
                            {"refValue": "1"},
                            {"refValue": "2"}
                        ],
                        "button": [{
                            "subType": "url",
                            "parameters": ["3"]
                        }]
                    }
                }
            }
            
            logger.info(f"📦 Payload JSON construit avec refValue pour le bouton")
            
            endpoint = self.connection_string.split('endpoint=')[1].split(';')[0].rstrip('/')
            access_key = self.connection_string.split('accesskey=')[1].split(';')[0]
            api_version = "2024-08-30"
            url = f"{endpoint}/messages/notifications:send?api-version={api_version}"
            
            body = json.dumps(payload)
            body_bytes = body.encode('utf-8')
            
            utc_now = datetime.utcnow()
            date_str = utc_now.strftime('%a, %d %b %Y %H:%M:%S GMT')
            request_id = str(uuid.uuid4())
            
            content_hash = hashlib.sha256(body_bytes).digest()
            content_hash_b64 = base64.b64encode(content_hash).decode()
            
            host = endpoint.replace('https://', '').replace('http://', '')
            path_and_query = f"/messages/notifications:send?api-version={api_version}"
            
            string_to_sign = f"POST\n{path_and_query}\n{date_str};{host};{content_hash_b64}"
            decoded_key = base64.b64decode(access_key)
            hmac_obj = hmac.new(decoded_key, string_to_sign.encode('utf-8'), hashlib.sha256)
            signature = base64.b64encode(hmac_obj.digest()).decode()
            
            headers = {
                'Content-Type': 'application/json',
                'x-ms-date': date_str,
                'host': host,
                'x-ms-content-sha256': content_hash_b64,
                'Authorization': f'HMAC-SHA256 SignedHeaders=x-ms-date;host;x-ms-content-sha256&Signature={signature}',
                'Repeatability-Request-ID': request_id,
                'Repeatability-First-Sent': date_str,
            }
            
            logger.info(f"🔄 Envoi à Azure ACS...")
            logger.debug(f"Payload complet:\n{json.dumps(payload, indent=2, ensure_ascii=False)}")
            
            response = requests.post(url, headers=headers, data=body_bytes, timeout=30)
            
            logger.info(f"📡 Response status: {response.status_code}")
            
            if response.status_code in [200, 201, 202]:
                result = response.json()
                logger.info(f"✅ Template envoyé avec succès!")
                logger.info(f"📨 Response: {result}")
                
                class Receipt:
                    def __init__(self, data):
                        receipts = data.get('receipts', [{}])
                        if receipts:
                            self.message_id = receipts[0].get('messageId', 'unknown')
                            self.to = receipts[0].get('to', clean_number)
                        else:
                            self.message_id = 'unknown'
                            self.to = clean_number
                
                return Receipt(result)
            else:
                error_data = response.json()
                logger.error(f"❌ Erreur Azure API ({response.status_code}): {error_data}")
                
                # Afficher les détails de l'erreur innerError si disponible
                if 'error' in error_data and 'innererror' in error_data['error']:
                    inner_error = error_data['error']['innererror']
                    logger.error(f"🔍 Inner Error Code: {inner_error.get('code', 'N/A')}")
                    logger.error(f"🔍 Inner Error Message: {inner_error.get('message', 'N/A')}")
                
                return None
            
        except Exception as e:
            logger.error(f"❌ Échec envoi template '{template_name}': {e}")
            logger.exception("Traceback complet:")
            return None
    
    def send_invoice_pdf(self, recipient_number: str, customer_name: str, 
                        pdf_url: str, invoice_number: str = None):
        """Envoie une facture PDF en utilisant le template 'claris'."""
        try:
            clean_number = recipient_number.replace('whatsapp:', '').strip()
            if not clean_number.startswith('+'):
                clean_number = '+' + clean_number
                
            file_name = f"{invoice_number}.pdf" if invoice_number else "invoice.pdf"
            
            logger.info(f"📤 Envoi facture PDF à {clean_number}")
            
            template_values = [
                MessageTemplateDocument(name="document", url=pdf_url, file_name=file_name),
                MessageTemplateText(name="1", text=customer_name),
            ]

            template_bindings = WhatsAppMessageTemplateBindings(
                header=[WhatsAppMessageTemplateBindingsComponent(ref_value="document")],
                body=[WhatsAppMessageTemplateBindingsComponent(ref_value="1")],
            )

            message_template = MessageTemplate(
                name="claris",
                language="fr",
                template_values=template_values,
                bindings=template_bindings,
            )

            template_content = TemplateNotificationContent(
                channel_registration_id=self.acs_channel_id,
                to=[clean_number],
                template=message_template,
            )

            send_message_result = self.client.send(template_content)
            receipt = send_message_result.receipts[0]
            
            logger.info(f"✅ Facture PDF envoyée - ID: {receipt.message_id}")
            return receipt
            
        except Exception as e:
            logger.error(f"❌ Échec envoi facture PDF: {e}")
            logger.exception("Traceback:")
            return None

    def send_quote_pdf(self, recipient_number: str, customer_name: str, 
                       pdf_url: str, quote_number: str = None):
        """Envoie un DEVIS PDF."""
        try:
            clean_number = recipient_number.replace('whatsapp:', '').strip()
            if not clean_number.startswith('+'):
                clean_number = '+' + clean_number
                
            file_name = f"Devis_{quote_number}.pdf" if quote_number else "devis.pdf"
            
            logger.info(f"📤 Envoi DEVIS PDF à {clean_number}")
            
            template_values = [
                MessageTemplateDocument(name="document", url=pdf_url, file_name=file_name),
                MessageTemplateText(name="1", text=customer_name),
            ]

            template_bindings = WhatsAppMessageTemplateBindings(
                header=[WhatsAppMessageTemplateBindingsComponent(ref_value="document")],
                body=[WhatsAppMessageTemplateBindingsComponent(ref_value="1")],
            )

            message_template = MessageTemplate(
                name="claris",
                language="fr",
                template_values=template_values,
                bindings=template_bindings,
            )

            template_content = TemplateNotificationContent(
                channel_registration_id=self.acs_channel_id,
                to=[clean_number],
                template=message_template,
            )

            send_message_result = self.client.send(template_content)
            receipt = send_message_result.receipts[0]
            
            logger.info(f"✅ DEVIS PDF envoyé - ID: {receipt.message_id}")
            return receipt
            
        except Exception as e:
            logger.error(f"❌ Échec envoi DEVIS PDF: {e}")
            logger.exception("Traceback:")
            return None

    def download_media(self, media_id: str):
        """Télécharge un fichier média depuis Azure Communication Services."""
        try:
            logger.info(f"⬇️ Téléchargement média ID: {media_id}")
            
            from azure.communication.messages import NotificationMessagesClient
            from azure.core.exceptions import HttpResponseError
            
            try:
                client = NotificationMessagesClient.from_connection_string(
                    self.connection_string
                )
                
                endpoint = self.connection_string.split('endpoint=')[1].split(';')[0].rstrip('/')
                api_version = "2024-08-30"
                download_url = f"{endpoint}/messages/streams/{media_id}?api-version={api_version}"
                
                logger.info(f"🔗 URL: {download_url}")
                
                from azure.core.pipeline import Pipeline
                from azure.core.pipeline.transport import RequestsTransport
                from azure.core.pipeline.policies import (
                    HeadersPolicy,
                    UserAgentPolicy,
                    RetryPolicy,
                )
                from azure.core.rest import HttpRequest
                from azure.communication.messages._shared.policy import HMACCredentialsPolicy
                from azure.core.credentials import AzureKeyCredential
                
                access_key = self.connection_string.split('accesskey=')[1].split(';')[0]
                credential = AzureKeyCredential(access_key)
                
                transport = RequestsTransport()
                
                policies = [
                    HeadersPolicy(),
                    UserAgentPolicy("python-whatsapp-client"),
                    HMACCredentialsPolicy(endpoint, credential),
                    RetryPolicy(),
                ]
                
                pipeline = Pipeline(transport=transport, policies=policies)
                
                request = HttpRequest(
                    method="GET",
                    url=download_url,
                )
                
                response = pipeline.run(request)
                http_response = response.http_response
                
                logger.info(f"📡 Response status: {http_response.status_code}")
                
                if http_response.status_code == 200:
                    content = http_response.body()
                    logger.info(f"✅ Fichier téléchargé: {len(content)} bytes")
                    return content
                else:
                    error_text = http_response.text() if hasattr(http_response, 'text') else str(http_response.body())
                    logger.error(f"❌ Erreur HTTP {http_response.status_code}: {error_text[:500]}")
                    return None
                    
            except ImportError as ie:
                logger.warning(f"⚠️ SDK policy non disponible, utilisation de requests: {ie}")
                
                import requests
                endpoint = self.connection_string.split('endpoint=')[1].split(';')[0].rstrip('/')
                api_version = "2024-08-30"
                download_url = f"{endpoint}/messages/streams/{media_id}?api-version={api_version}"
                
                response = requests.get(download_url, timeout=30)
                
                logger.info(f"📡 Response status: {response.status_code}")
                
                if response.status_code == 200:
                    logger.info(f"✅ Fichier téléchargé: {len(response.content)} bytes")
                    return response.content
                else:
                    logger.error(f"❌ Erreur HTTP {response.status_code}: {response.text[:500]}")
                    return None
                
        except Exception as e:
            logger.error(f"❌ Erreur download_media: {e}")
            logger.exception("Traceback:")
            return None