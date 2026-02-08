# whatsapp/whatsapp_identity_handler.py
"""
🆔 Gestionnaire de questions sur l'identité utilisateur
Détection intelligente via GPT - Sans mots-clés !
"""

import logging
import json
from typing import Dict, Optional
from Utilisateurs.models import Users

logger = logging.getLogger(__name__)


def handle_identity_question(user: Users, from_number: str, message_text: str) -> bool:
    """
    Détecte et répond aux questions sur l'identité de l'utilisateur.
    Utilise GPT pour détecter intelligemment les questions d'identité.
    
    Args:
        user: L'utilisateur qui pose la question
        from_number: Numéro WhatsApp
        message_text: Message reçu
    
    Returns:
        bool: True si c'est une question d'identité (traitée), False sinon
    """
    try:
        logger.info(f"🔍 Analyse intelligente du message: '{message_text}'")
        
        # 🤖 DÉTECTION VIA GPT
        detection_result = detect_identity_question_with_gpt(message_text)
        
        if not detection_result['is_identity_question']:
            logger.info(f"❌ Pas une question d'identité (GPT)")
            return False
        
        logger.info(f"✅ Question d'identité détectée par GPT!")
        logger.info(f"   - Type: {detection_result['question_type']}")
        logger.info(f"   - Confiance: {detection_result['confidence']}")
        logger.info(f"🆔 Question d'identité de {user.first_name} {user.last_name}")
        
        # 📋 COLLECTER LES INFORMATIONS
        user_info = get_user_complete_info(user)
        
        # 🎯 GÉNÉRER LA RÉPONSE SELON LE TYPE DÉTECTÉ
        question_type = detection_result['question_type']
        
        if question_type == 'full_identity':
            # Question complète (identité + entreprise)
            response = generate_full_identity_response(user_info)
        elif question_type == 'personal_identity':
            # Seulement identité personnelle
            response = generate_personal_identity_response(user_info)
        elif question_type == 'company_identity':
            # Seulement entreprise
            response = generate_company_identity_response(user_info)
        else:
            # Par défaut: réponse complète
            response = generate_full_identity_response(user_info)
        
        # 📤 ENVOYER LA RÉPONSE
        from .views import send_automated_response
        send_automated_response(from_number, response)
        
        logger.info("✅ Réponse d'identité envoyée")
        return True
        
    except Exception as e:
        logger.error(f"❌ Erreur handle_identity_question: {e}")
        logger.exception("Traceback:")
        return False


def detect_identity_question_with_gpt(message_text: str) -> Dict:
    """
    🤖 Utilise GPT pour détecter si le message est une question d'identité.
    
    Returns:
        {
            'is_identity_question': bool,
            'question_type': 'full_identity' | 'personal_identity' | 'company_identity' | None,
            'confidence': 'high' | 'medium' | 'low'
        }
    """
    try:
        from .whatsapp_message_generator import get_message_generator
        msg_gen = get_message_generator()
        
        # Si GPT n'est pas disponible, utiliser fallback simple
        if not msg_gen or not msg_gen.client:
            logger.warning("⚠️ GPT non disponible, utilisation fallback")
            return detect_identity_question_fallback(message_text)
        
        # 🎯 PROMPT POUR DÉTECTER LES QUESTIONS D'IDENTITÉ
        system_prompt = """Tu es un expert en analyse de questions utilisateur.

Ta tâche: Déterminer si un message est une QUESTION D'IDENTITÉ.

DÉFINITIONS:
- Question d'identité PERSONNELLE: L'utilisateur veut savoir QUI IL EST (son nom, ses coordonnées, son rôle)
- Question d'identité ENTREPRISE: L'utilisateur veut savoir À QUELLE ENTREPRISE/SOCIÉTÉ il est rattaché
- Question d'identité COMPLÈTE: L'utilisateur veut les deux informations

EXEMPLES de questions d'identité:
✅ "Qui je suis ?"
✅ "C'est quoi mon nom ?"
✅ "Quelle est mon entreprise ?"
✅ "Je suis rattaché à quelle société ?"
✅ "Mes informations"
✅ "Mon profil"
✅ "À quel cabinet je travaille ?"
✅ "Who am I?"
✅ "What company do I work for?"

EXEMPLES qui NE SONT PAS des questions d'identité:
❌ "Comment créer une facture ?"
❌ "Aide"
❌ "Bonjour"
❌ "Merci"
❌ "Créer un devis"

RÉPONSE:
Réponds UNIQUEMENT avec un JSON valide (pas de markdown):
{
  "is_identity_question": true/false,
  "question_type": "full_identity" OU "personal_identity" OU "company_identity" OU null,
  "confidence": "high" OU "medium" OU "low"
}"""

        user_prompt = f"""Analyse ce message utilisateur:

"{message_text}"

Est-ce une question d'identité? Réponds en JSON."""

        logger.info(f"🤖 Appel GPT pour détection...")
        
        response = msg_gen.client.chat.completions.create(
            model=msg_gen.deployment,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.3,  # Basse température pour plus de cohérence
            max_tokens=100
        )
        
        gpt_response = response.choices[0].message.content.strip()
        logger.info(f"📥 Réponse GPT brute: {gpt_response}")
        
        # Nettoyer la réponse (enlever markdown si présent)
        gpt_response_clean = gpt_response.replace('```json', '').replace('```', '').strip()
        
        # Parser le JSON
        result = json.loads(gpt_response_clean)
        
        logger.info(f"✅ Détection GPT réussie: {result}")
        
        return result
        
    except json.JSONDecodeError as je:
        logger.error(f"❌ Erreur parsing JSON GPT: {je}")
        logger.error(f"   Réponse brute: {gpt_response}")
        return detect_identity_question_fallback(message_text)
        
    except Exception as e:
        logger.error(f"❌ Erreur détection GPT: {e}")
        logger.exception("Traceback:")
        return detect_identity_question_fallback(message_text)


def detect_identity_question_fallback(message_text: str) -> Dict:
    """
    Détection fallback basique si GPT n'est pas disponible.
    Utilise des mots-clés simples comme filet de sécurité.
    """
    message_lower = message_text.lower().strip()
    
    # Mots-clés basiques pour fallback
    identity_keywords = ['qui je suis', 'qui suis-je', 'mon nom', 'mes informations', 'mon profil', 'who am i']
    company_keywords = ['quelle entreprise', 'mon entreprise', 'quel cabinet', 'quelle société', 'my company']
    
    is_identity = any(kw in message_lower for kw in identity_keywords)
    is_company = any(kw in message_lower for kw in company_keywords)
    
    if is_identity and is_company:
        return {
            'is_identity_question': True,
            'question_type': 'full_identity',
            'confidence': 'medium'
        }
    elif is_identity:
        return {
            'is_identity_question': True,
            'question_type': 'personal_identity',
            'confidence': 'medium'
        }
    elif is_company:
        return {
            'is_identity_question': True,
            'question_type': 'company_identity',
            'confidence': 'medium'
        }
    else:
        return {
            'is_identity_question': False,
            'question_type': None,
            'confidence': 'low'
        }


def get_user_complete_info(user: Users) -> Dict:
    """
    Récupère toutes les informations de l'utilisateur.
    Détecte automatiquement si c'est un cabinet ou une entreprise.
    """
    try:
        user_data = {
            # Informations personnelles
            'id': user.id,
            'first_name': user.first_name or '',
            'last_name': user.last_name or '',
            'full_name': f"{user.first_name or ''} {user.last_name or ''}".strip(),
            'email': user.email or '',
            'phone': user.phone or '',
            'username': getattr(user, 'username', None),
            
            # Rôle et permissions
            'role': getattr(user, 'role', None),
            'is_admin': getattr(user, 'is_admin', False),
            'is_active': getattr(user, 'is_active', True),
            
            # Type d'entité
            'is_cabinet': False,
            
            # Informations entreprise
            'entreprise_id': getattr(user, 'entreprise_id', None),
            'entreprise_name': None,
            'entreprise_ice': None,
            'entreprise_address': None,
            'entreprise_phone': None,
            'entreprise_email': None,
            
            # Informations cabinet
            'cabinet_id': getattr(user, 'cabinet_id', None),
            'cabinet_name': None,
            'cabinet_email': None,
            'cabinet_phone': None,
            'cabinet_address': None,
            'cabinet_ville': None,
            'societes_attachees': [],
        }
        
        # 🆕 PRIORITÉ 1: VÉRIFIER SI L'UTILISATEUR A UN CABINET_ID
        if user_data['cabinet_id']:
            logger.info(f"🏛️ Utilisateur avec cabinet_id: {user_data['cabinet_id']}")
            user_data = get_cabinet_info_direct(user, user_data)
            return user_data
        
        # 🏢 PRIORITÉ 2: RÉCUPÉRER LES INFOS DE L'ENTREPRISE
        if user_data['entreprise_id']:
            try:
                from Entreprises.models import Entreprises
                
                entreprise = Entreprises.objects.filter(
                    id=user_data['entreprise_id']
                ).first()
                
                if entreprise:
                    user_data['entreprise_name'] = entreprise.nom or ''
                    user_data['entreprise_ice'] = getattr(entreprise, 'ice', None)
                    user_data['entreprise_address'] = getattr(entreprise, 'adresse', None)
                    user_data['entreprise_phone'] = getattr(entreprise, 'telephone', None)
                    user_data['entreprise_email'] = getattr(entreprise, 'email', None)
                    
                    # 🏛️ VÉRIFIER SI L'ENTREPRISE A UN CABINET
                    cabinet_id = getattr(entreprise, 'cabinet_id', None)
                    
                    if cabinet_id:
                        logger.info(f"🏛️ Cette entreprise est rattachée à un cabinet: {cabinet_id}")
                        user_data['is_cabinet'] = False
                        logger.info(f"✅ Entreprise trouvée: {user_data['entreprise_name']}")
                    else:
                        # Vérifier si cette entreprise EST un cabinet
                        user_data = check_if_is_cabinet(user, user_data, entreprise)
                else:
                    logger.warning(f"⚠️ Entreprise ID {user_data['entreprise_id']} non trouvée")
                    
            except ImportError:
                logger.warning("⚠️ Modèle Entreprises non disponible")
            except Exception as e:
                logger.error(f"❌ Erreur récupération entreprise: {e}")
                logger.exception("Traceback:")
        
        return user_data
        
    except Exception as e:
        logger.error(f"❌ Erreur get_user_complete_info: {e}")
        logger.exception("Traceback:")
        return {}


def get_cabinet_info_direct(user: Users, user_data: Dict) -> Dict:
    """
    🆕 Récupère directement les informations du cabinet via cabinet_id.
    Utilisé quand l'utilisateur a un cabinet_id mais pas d'entreprise_id.
    """
    try:
        from cabinet.models import Cabinet
        from Entreprises.models import Entreprises
        
        cabinet_id = user_data['cabinet_id']
        
        # Récupérer le cabinet
        cabinet = Cabinet.objects.filter(id=cabinet_id).first()
        
        if not cabinet:
            logger.warning(f"⚠️ Cabinet ID {cabinet_id} non trouvé")
            return user_data
        
        logger.info(f"🏛️ CABINET TROUVÉ: {cabinet.nom}")
        
        # Remplir les informations du cabinet
        user_data['is_cabinet'] = True
        user_data['cabinet_id'] = cabinet.id
        user_data['cabinet_name'] = cabinet.nom or ''
        user_data['cabinet_email'] = cabinet.email or ''
        user_data['cabinet_phone'] = cabinet.telephone or ''
        user_data['cabinet_address'] = cabinet.adresse or ''
        user_data['cabinet_ville'] = cabinet.ville or ''
        
        # 🏢 RÉCUPÉRER TOUTES LES SOCIÉTÉS ATTACHÉES À CE CABINET
        societes = Entreprises.objects.filter(
            cabinet_id=cabinet.id
        ).values('id', 'nom', 'ice', 'telephone', 'email', 'adresse')
        
        user_data['societes_attachees'] = list(societes)
        
        logger.info(f"✅ Cabinet trouvé: {cabinet.nom}")
        logger.info(f"📊 Sociétés attachées: {len(user_data['societes_attachees'])}")
        
        return user_data
        
    except ImportError as ie:
        logger.warning(f"⚠️ Modèle Cabinet non disponible: {ie}")
        return user_data
    except Exception as e:
        logger.error(f"❌ Erreur get_cabinet_info_direct: {e}")
        logger.exception("Traceback:")
        return user_data


def check_if_is_cabinet(user: Users, user_data: Dict, entreprise) -> Dict:
    """
    Vérifie si l'entreprise est en fait un cabinet et récupère les sociétés attachées.
    """
    try:
        from cabinet.models import Cabinet
        from Entreprises.models import Entreprises
        
        # Chercher si cette entreprise correspond à un cabinet
        # (Vous pourriez avoir une relation directe ou utiliser l'email/nom)
        cabinet = Cabinet.objects.filter(
            email=entreprise.email
        ).first()
        
        # Ou chercher par nom si pas d'email
        if not cabinet and entreprise.nom:
            cabinet = Cabinet.objects.filter(
                nom__iexact=entreprise.nom
            ).first()
        
        if cabinet:
            logger.info(f"🏛️ CABINET DÉTECTÉ: {cabinet.nom}")
            user_data['is_cabinet'] = True
            user_data['cabinet_id'] = cabinet.id
            user_data['cabinet_name'] = cabinet.nom or ''
            user_data['cabinet_email'] = cabinet.email or ''
            user_data['cabinet_phone'] = cabinet.telephone or ''
            user_data['cabinet_address'] = cabinet.adresse or ''
            user_data['cabinet_ville'] = cabinet.ville or ''
            
            # 🏢 RÉCUPÉRER TOUTES LES SOCIÉTÉS ATTACHÉES À CE CABINET
            societes = Entreprises.objects.filter(
                cabinet_id=cabinet.id
            ).values('id', 'nom', 'ice', 'telephone', 'email', 'adresse')
            
            user_data['societes_attachees'] = list(societes)
            
            logger.info(f"✅ Cabinet trouvé: {cabinet.nom}")
            logger.info(f"📊 Sociétés attachées: {len(user_data['societes_attachees'])}")
        else:
            logger.info(f"✅ Entreprise trouvée (non-cabinet): {user_data['entreprise_name']}")
        
        return user_data
        
    except ImportError as ie:
        logger.warning(f"⚠️ Modèle Cabinet non disponible: {ie}")
        return user_data
    except Exception as e:
        logger.error(f"❌ Erreur check_if_is_cabinet: {e}")
        logger.exception("Traceback:")
        return user_data


def generate_full_identity_response(user_info: Dict) -> str:
    """
    Génère une réponse complète (identité personnelle + entreprise/cabinet).
    Utilise maintenant le format structuré au lieu de GPT.
    """
    try:
        from .whatsapp_message_generator import get_message_generator
        msg_gen = get_message_generator()
        
        # ✅ TOUJOURS utiliser le format structuré (pas GPT)
        return msg_gen._generate_identity_message_structured("full_identity", user_info)
        
    except Exception as e:
        logger.error(f"❌ Erreur generate_full_identity_response: {e}")
        logger.exception("Traceback:")
        return f"✅ Vous êtes {user_info.get('full_name', 'utilisateur')}."


def generate_personal_identity_response(user_info: Dict) -> str:
    """
    Génère une réponse sur l'identité personnelle uniquement.
    """
    try:
        from .whatsapp_message_generator import get_message_generator
        msg_gen = get_message_generator()
        
        # ✅ Utiliser le format structuré
        return msg_gen._generate_identity_message_structured("personal_identity", user_info)
        
    except Exception as e:
        logger.error(f"❌ Erreur generate_personal_identity_response: {e}")
        return f"Vous êtes {user_info.get('full_name', 'utilisateur')}."


def generate_company_identity_response(user_info: Dict) -> str:
    """
    Génère une réponse sur l'entreprise/cabinet uniquement.
    """
    try:
        from .whatsapp_message_generator import get_message_generator
        msg_gen = get_message_generator()
        
        # ✅ Utiliser le format structuré
        return msg_gen._generate_identity_message_structured("company_identity", user_info)
        
    except Exception as e:
        logger.error(f"❌ Erreur generate_company_identity_response: {e}")
        logger.exception("Traceback:")
        
        if user_info.get('is_cabinet'):
            return f"Vous êtes rattaché au cabinet {user_info.get('cabinet_name', 'inconnu')}."
        else:
            return f"Vous êtes attaché à {user_info.get('entreprise_name', 'une entreprise')}."