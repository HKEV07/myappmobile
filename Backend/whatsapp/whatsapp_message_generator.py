# whatsapp/whatsapp_message_generator.py
"""
🤖 Générateur intelligent de messages WhatsApp via Azure OpenAI
Messages structurés pour l'identité des cabinets
"""

import logging
import json
import os
from openai import AzureOpenAI
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class WhatsAppMessageGenerator:
    """
    Classe pour générer tous les messages WhatsApp via GPT
    Version optimisée avec templates pour cabinets
    """
    
    def __init__(self):
        """Initialise le client Azure OpenAI"""
        self.api_key = os.getenv("AZURE_OPENAI_KEY")
        self.endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        self.deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
        
        if not all([self.api_key, self.endpoint, self.deployment]):
            logger.error("⚠️ Configuration Azure OpenAI manquante")
            self.client = None
        else:
            self.client = AzureOpenAI(
                api_key=self.api_key,
                azure_endpoint=self.endpoint,
                api_version="2024-02-15-preview"
            )
            logger.info("✅ WhatsAppMessageGenerator initialisé")
    
    def _generate_message(self, message_type: str, context: Dict[str, Any]) -> str:
        """
        Génère un message via GPT selon le type et le contexte
        """
        try:
            # 🆕 GESTION SPÉCIALE POUR LES MESSAGES D'IDENTITÉ
            if message_type in ['personal_identity', 'company_identity', 'full_identity']:
                return self._generate_identity_message_structured(message_type, context)
            
            if not self.client:
                logger.warning("⚠️ GPT non disponible, utilisation message par défaut")
                return self._get_fallback_message(message_type, context)
            
            system_prompt = self._get_system_prompt(message_type)
            user_prompt = self._build_user_prompt(message_type, context)
            
            logger.info(f"🤖 Génération message type: {message_type}")
            
            response = self.client.chat.completions.create(
                model=self.deployment,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=500  # Augmenté pour les messages détaillés
            )
            
            message = response.choices[0].message.content.strip()
            logger.info(f"✅ Message généré: {len(message)} caractères")
            
            return message
            
        except Exception as e:
            logger.error(f"❌ Erreur génération message: {e}")
            logger.exception("Traceback:")
            return self._get_fallback_message(message_type, context)
    
    def _generate_identity_message_structured(self, message_type: str, user_info: Dict) -> str:
        """
        🆕 Génère un message d'identité structuré selon votre format exact
        """
        try:
            full_name = user_info.get('full_name', 'Utilisateur')
            
            # 🏛️ SI C'EST UN CABINET
            if user_info.get('is_cabinet'):
                return self._format_cabinet_identity_message(user_info)
            
            # 🏢 SI C'EST UNE ENTREPRISE CLASSIQUE
            else:
                return self._format_entreprise_identity_message(user_info)
        
        except Exception as e:
            logger.error(f"❌ Erreur _generate_identity_message_structured: {e}")
            logger.exception("Traceback:")
            return f"✅ Bonjour {user_info.get('full_name', 'Utilisateur')}"
    
    def _format_cabinet_identity_message(self, user_info: Dict) -> str:
        """
        🏛️ Formate le message pour un utilisateur cabinet selon votre template exact
        """
        full_name = user_info.get('full_name', 'Utilisateur')
        cabinet_name = user_info.get('cabinet_name', 'N/A')
        cabinet_email = user_info.get('cabinet_email', '')
        cabinet_phone = user_info.get('cabinet_phone', '')
        cabinet_ville = user_info.get('cabinet_ville', '')
        cabinet_address = user_info.get('cabinet_address', '')
        societes = user_info.get('societes_attachees', [])
        
        # 📋 CONSTRUCTION DU MESSAGE
        message = f"✅ Bonjour {full_name},\n"
        message += f"Voici vos informations enregistrées :\n\n"
        
        # 🏛️ INFORMATIONS DU CABINET
        message += f"📊 **CABINET**\n"
        message += f"• Nom du cabinet : {cabinet_name}\n"
        
        if cabinet_email:
            message += f"• Email : {cabinet_email}\n"
        
        if cabinet_phone:
            message += f"• Téléphone : {cabinet_phone}\n"
        
        if cabinet_ville:
            message += f"• Ville : {cabinet_ville}\n"
        
        if cabinet_address:
            message += f"• Adresse : {cabinet_address}\n"
        
        # 🏢 SOCIÉTÉS GÉRÉES
        if societes and len(societes) > 0:
            message += f"\n🏢 **SOCIÉTÉS QUE VOUS GÉREZ** ({len(societes)} société(s))\n\n"
            
            for i, societe in enumerate(societes, 1):
                message += f"**{i}. {societe.get('nom', 'N/A')}**\n"
                
                if societe.get('ice'):
                    message += f"   • ICE : {societe['ice']}\n"
                
                if societe.get('email'):
                    message += f"   • Email : {societe['email']}\n"
                
                if societe.get('telephone'):
                    message += f"   • Téléphone : {societe['telephone']}\n"
                
                if societe.get('adresse'):
                    message += f"   • Adresse : {societe['adresse']}\n"
                
                message += "\n"
        
        else:
            message += f"\n⚠️ Aucune société n'est actuellement rattachée à votre cabinet.\n"
            message += f"💡 Ajoutez vos clients depuis votre espace web.\n"
        
        # 🎯 FOOTER
        message += f"\nBesoin d'une mise à jour ? 😊\n"
        message += f"💬 Tapez 'aide' pour voir les options disponibles."
        
        return message
    
    def _format_entreprise_identity_message(self, user_info: Dict) -> str:
        """
        🏢 Formate le message pour une entreprise classique
        """
        full_name = user_info.get('full_name', 'Utilisateur')
        entreprise_name = user_info.get('entreprise_name', '')
        entreprise_ice = user_info.get('entreprise_ice', '')
        entreprise_email = user_info.get('entreprise_email', '')
        entreprise_phone = user_info.get('entreprise_phone', '')
        entreprise_address = user_info.get('entreprise_address', '')
        
        message = f"✅ Bonjour {full_name},\n"
        message += f"Voici vos informations enregistrées :\n\n"
        
        if entreprise_name:
            message += f"🏢 **ENTREPRISE**\n"
            message += f"• Nom : {entreprise_name}\n"
            
            if entreprise_ice:
                message += f"• ICE : {entreprise_ice}\n"
            
            if entreprise_email:
                message += f"• Email : {entreprise_email}\n"
            
            if entreprise_phone:
                message += f"• Téléphone : {entreprise_phone}\n"
            
            if entreprise_address:
                message += f"• Adresse : {entreprise_address}\n"
        else:
            message += f"⚠️ Aucune entreprise n'est associée à votre compte.\n"
        
        message += f"\nBesoin d'une mise à jour ? 😊\n"
        message += f"💬 Tapez 'aide' pour voir les options disponibles."
        
        return message
    
    def _get_system_prompt(self, message_type: str) -> str:
        """Retourne le prompt système selon le type de message"""
        
        base_instructions = """Tu es un assistant professionnel WhatsApp pour une application de gestion commerciale au Maroc.

STYLE:
- Messages courts et directs (3-5 lignes max)
- 1 emoji au début uniquement
- Français professionnel marocain
- Informations essentielles affichées clairement
- Pas de formules inutiles"""

        specific_prompts = {
            "welcome": base_instructions + "\n\nMessage d'accueil chaleureux en 2 lignes.",
            "help": base_instructions + "\n\nListe des options disponibles en 3-4 lignes.",
            "devis_help": base_instructions + "\n\nExplication création devis en 2-3 lignes.",
            "facture_help": base_instructions + "\n\nExplication création facture en 2-3 lignes.",
            "client_not_found": base_instructions + "\n\nClient non trouvé + suggestion en 2 lignes.",
            "produits_not_found": base_instructions + "\n\nProduits non trouvés + suggestion en 2 lignes.",
            "devis_processing": base_instructions + "\n\nDevis en cours avec détails clés en 2 lignes.",
            "devis_success": base_instructions + "\n\nDevis créé avec succès + détails en 3-4 lignes.",
            "facture_processing": base_instructions + "\n\nFacture en cours en 2 lignes.",
            "facture_success": base_instructions + "\n\nFacture créée avec succès en 3 lignes.",
            "confirm_client": base_instructions + "\n\nConfirmation client avec toutes les informations.",
            "confirm_produits": base_instructions + "\n\nConfirmation produits avec détails complets.",
            "error": base_instructions + "\n\nMessage d'erreur + action en 2 lignes.",
            "thank_you": base_instructions + "\n\nRemerciement en 1 ligne.",
            "unknown_request": base_instructions + "\n\nDemande non comprise en 2 lignes."
        }
        
        return specific_prompts.get(message_type, base_instructions)
    
    def _build_user_prompt(self, message_type: str, context: Dict[str, Any]) -> str:
        """Construit le prompt utilisateur avec le contexte"""
        
        if message_type == "confirm_client":
            client = context
            details = []
            
            if client.get('nom'):
                details.append(f"Nom: {client['nom']}")
            if client.get('societe'):
                details.append(f"Société: {client['societe']}")
            if client.get('ice'):
                details.append(f"ICE: {client['ice']}")
            if client.get('telephone'):
                details.append(f"Téléphone: {client['telephone']}")
            if client.get('email'):
                details.append(f"Email: {client['email']}")
            
            adresse_parts = []
            if client.get('adresse'):
                adresse_parts.append(client['adresse'])
            if client.get('complement_adresse'):
                adresse_parts.append(client['complement_adresse'])
            if client.get('code_postal') or client.get('ville'):
                ville_cp = f"{client.get('code_postal', '')} {client.get('ville', '')}".strip()
                adresse_parts.append(ville_cp)
            if client.get('pays'):
                adresse_parts.append(client['pays'])
            
            if adresse_parts:
                details.append(f"Adresse: {', '.join(adresse_parts)}")
            
            client_info = "\n".join(details)
            
            return f"""Génère un message de confirmation pour ce client avec TOUTES ces informations:

{client_info}

Format professionnel avec émoji, détails clairs, puis "Confirmez-vous? (OUI/NON)"
"""
        
        elif message_type == "confirm_produits":
            produits = context.get('produits', [])
            client_name = context.get('client_name', 'Client')
            
            produits_details = []
            for i, p in enumerate(produits, 1):
                prod_text = f"{i}. "
                if p.get('ref'):
                    prod_text += f"[{p['ref']}] "
                prod_text += f"{p['nom']}"
                prod_text += f"\n   Qté: {p['quantite']} {p.get('unite', 'unité')} × {p['prix_vente']:.2f} MAD HT"
                prod_text += f" (TVA {p['tva']}%)"
                
                montant_ligne = p['prix_vente'] * p['quantite']
                prod_text += f"\n   Total ligne: {montant_ligne:.2f} MAD HT"
                
                if p.get('stock_disponible') is not None:
                    stock_status = "✅" if p.get('stock_suffisant') else "⚠️"
                    prod_text += f"\n   {stock_status} Stock disponible: {p['stock_disponible']}"
                
                produits_details.append(prod_text)
            
            produits_text = "\n\n".join(produits_details)
            
            total_ht = context.get('total_ht', 0)
            total_tva = context.get('total_tva', 0)
            total_ttc = context.get('total_ttc', 0)
            
            if isinstance(total_ht, str):
                total_ht = float(total_ht.replace(',', ''))
            if isinstance(total_tva, str):
                total_tva = float(total_tva.replace(',', ''))
            if isinstance(total_ttc, str):
                total_ttc = float(total_ttc.replace(',', ''))
            
            return f"""Génère un message de confirmation pour le client {client_name} avec ces produits:

{produits_text}

TOTAUX:
- Total HT: {total_ht:.2f} MAD
- Total TVA: {total_tva:.2f} MAD
- Total TTC: {total_ttc:.2f} MAD

Format clair et professionnel, puis "Confirmez-vous? (OUI/NON)"
"""
        
        prompts = {
            "welcome": f"""Message d'accueil pour {context.get('user_name', 'le client')}.
Exemple: "👋 Bonjour [nom]! Je suis là pour vous aider." """,
            
            "help": """Liste les options disponibles.""",
            
            "devis_help": """Explique comment créer un devis.""",
            
            "facture_help": """Explique comment créer une facture.""",
            
            "error": f"""Erreur: {context.get('error_message', 'technique')}.""",
            
            "thank_you": """Remerciement.""",
            
            "unknown_request": """Demande non comprise."""
        }
        
        return prompts.get(message_type, f"Génère un message professionnel: {context}")
    
    def _get_fallback_message(self, message_type: str, context: Dict[str, Any]) -> str:
        """Messages de secours si GPT n'est pas disponible"""
        
        user_name = context.get('user_name', 'Client')
        
        if message_type == "confirm_client":
            client = context
            msg = f"👤 **CONFIRMATION CLIENT**\n\n"
            
            if client.get('nom'):
                msg += f"📝 Nom: {client['nom']}\n"
            if client.get('societe'):
                msg += f"🏢 Société: {client['societe']}\n"
            if client.get('ice'):
                msg += f"🆔 ICE: {client['ice']}\n"
            if client.get('telephone'):
                msg += f"📞 Tél: {client['telephone']}\n"
            if client.get('email'):
                msg += f"📧 Email: {client['email']}\n"
            
            adresse_parts = []
            if client.get('adresse'):
                adresse_parts.append(client['adresse'])
            if client.get('complement_adresse'):
                adresse_parts.append(client['complement_adresse'])
            if client.get('code_postal') or client.get('ville'):
                adresse_parts.append(f"{client.get('code_postal', '')} {client.get('ville', '')}".strip())
            if client.get('pays'):
                adresse_parts.append(client['pays'])
            
            if adresse_parts:
                msg += f"📍 Adresse: {', '.join(adresse_parts)}\n"
            
            msg += f"\n✅ Confirmez-vous ce client? (OUI/NON)"
            return msg
        
        elif message_type == "confirm_produits":
            produits = context.get('produits', [])
            client_name = context.get('client_name', 'Client')
            
            msg = f"🛒 **CONFIRMATION PRODUITS**\n"
            msg += f"Client: {client_name}\n\n"
            
            for i, p in enumerate(produits, 1):
                msg += f"{i}. "
                if p.get('ref'):
                    msg += f"[{p['ref']}] "
                msg += f"{p['nom']}\n"
                msg += f"   Qté: {p['quantite']} × {p['prix_vente']:.2f} MAD (TVA {p['tva']}%)\n"
                montant_ligne = p['prix_vente'] * p['quantite']
                msg += f"   Total: {montant_ligne:.2f} MAD HT\n"
                
                if p.get('stock_disponible') is not None:
                    stock_icon = "✅" if p.get('stock_suffisant') else "⚠️"
                    msg += f"   {stock_icon} Stock: {p['stock_disponible']}\n"
                msg += "\n"
            
            total_ht = context.get('total_ht', 0)
            total_tva = context.get('total_tva', 0)
            total_ttc = context.get('total_ttc', 0)
            
            if isinstance(total_ht, str):
                total_ht = float(total_ht.replace(',', ''))
            if isinstance(total_tva, str):
                total_tva = float(total_tva.replace(',', ''))
            if isinstance(total_ttc, str):
                total_ttc = float(total_ttc.replace(',', ''))
            
            msg += f"💰 **TOTAUX**\n"
            msg += f"Total HT: {total_ht:.2f} MAD\n"
            msg += f"Total TVA: {total_tva:.2f} MAD\n"
            msg += f"Total TTC: {total_ttc:.2f} MAD\n"
            msg += f"\n✅ Confirmez-vous? (OUI/NON)"
            return msg
        
        fallbacks = {
            "welcome": f"👋 Bonjour {user_name}!",
            "help": "📋 Options: Factures, Devis, Relevés, Support",
            "error": "❌ Une erreur est survenue.",
        }
        
        return fallbacks.get(message_type, "Message reçu.")
    
    # ========================================
    # MÉTHODES PUBLIQUES
    # ========================================
    
    def generate_welcome_message(self, user_name: str) -> str:
        """Message d'accueil"""
        return self._generate_message("welcome", {"user_name": user_name})
    
    def generate_help_message(self, user_name: str) -> str:
        """Message d'aide général"""
        return self._generate_message("help", {"user_name": user_name})
    
    def generate_devis_help_message(self, user_name: str) -> str:
        """Message d'aide pour les devis"""
        return self._generate_message("devis_help", {"user_name": user_name})
    
    def generate_facture_help_message(self, user_name: str) -> str:
        """Message d'aide pour les factures"""
        return self._generate_message("facture_help", {"user_name": user_name})
    
    def generate_error_message(self, error_message: str, context: str = "") -> str:
        """Message d'erreur"""
        return self._generate_message("error", {
            "error_message": error_message,
            "context": context
        })
    
    def generate_thank_you_message(self, user_name: str) -> str:
        """Message de remerciement"""
        return self._generate_message("thank_you", {"user_name": user_name})
    
    def generate_unknown_request_message(self, message: str, user_name: str) -> str:
        """Message pour demande non comprise"""
        return self._generate_message("unknown_request", {
            "message": message,
            "user_name": user_name
        })


# ========================================
# INSTANCE GLOBALE
# ========================================

_message_generator = None

def get_message_generator() -> WhatsAppMessageGenerator:
    """Retourne l'instance globale du générateur de messages"""
    global _message_generator
    if _message_generator is None:
        _message_generator = WhatsAppMessageGenerator()
    return _message_generator