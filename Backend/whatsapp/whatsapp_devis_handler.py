# whatsapp/whatsapp_devis_handler.py
"""
🤖 Module de gestion intelligente des devis via WhatsApp avec Azure OpenAI
Extraction automatique du client et des produits depuis n'importe quel format de message
"""

import logging
import json
import os
from datetime import datetime, date
import re
from django.core.cache import cache
from django.db.models import Q
from openai import AzureOpenAI
from celery import shared_task

from .whatsapp_message_generator import get_message_generator

logger = logging.getLogger(__name__)

msg_gen = get_message_generator()


# ⚙️ Initialiser le client Azure OpenAI
api_key = os.getenv("AZURE_OPENAI_KEY")
endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT")

if not api_key or not endpoint or not deployment_name:
    logger.error("⚠️ Variables Azure OpenAI manquantes")
    client_openai = None
else:
    client_openai = AzureOpenAI(
        api_key=api_key,
        azure_endpoint=endpoint,
        api_version="2024-02-15-preview"
    )
    logger.info("✅ Azure OpenAI initialisé avec succès")


# ========================================
# 🔧 HELPER: ENVOI MESSAGE WHATSAPP
# ========================================

def _send_whatsapp_message(to_number, message_text):
    """Helper interne pour envoyer un message WhatsApp"""
    try:
        from whatsapp.services import WhatsappService
        whatsapp_service = WhatsappService()
        return whatsapp_service.send_text_message(to_number, message_text)
    except Exception as e:
        logger.error(f"❌ Erreur envoi message WhatsApp: {e}")
        return None


# ========================================
# 🎯 TRAITEMENT DEMANDE DEVIS
# ========================================

def process_devis_request(user, from_number, message_text, entreprise_id):
    """Point d'entrée pour traiter une demande de devis avec extraction intelligente"""
    try:
        logger.info(f"📋 Traitement demande devis: {message_text}")
        
        if not client_openai:
            logger.error("❌ Azure OpenAI non configuré")
            # 🆕 Message d'erreur généré par GPT
            error_msg = msg_gen.generate_error_message(
                "Service temporairement indisponible",
                "Configuration OpenAI manquante"
            )
            _send_whatsapp_message(from_number, error_msg)
            return
        
        logger.info("🤖 Extraction intelligente via Azure OpenAI...")
        extracted_data = extract_devis_info_with_ai(message_text)
        
        if not extracted_data or not extracted_data.get('is_devis_request'):
            logger.warning("⚠️ Ce n'est pas une demande de devis")
            send_devis_help(from_number, user)
            return
        
        logger.info(f"✅ Données extraites: {json.dumps(extracted_data, indent=2, ensure_ascii=False)}")
        
        client_query = extracted_data.get('client_identifier')
        produits_list = extracted_data.get('produits', [])
        
        if not client_query:
            # 🆕 Message GPT pour client manquant
            error_msg = msg_gen.generate_error_message(
                "Impossible d'identifier le client",
                "Veuillez mentionner le nom, ICE, email ou téléphone du client"
            )
            _send_whatsapp_message(from_number, error_msg)
            return
        
        if not produits_list or len(produits_list) == 0:
            # 🆕 Message GPT pour produits manquants
            error_msg = msg_gen.generate_error_message(
                "Aucun produit détecté",
                "Veuillez mentionner les produits avec leurs quantités"
            )
            _send_whatsapp_message(from_number, error_msg)
            return
        
        logger.info(f"🔍 Recherche client: {client_query}")
        client_info = find_client(client_query, entreprise_id)
        
        if not client_info:
            send_client_not_found(from_number, client_query, user)
            return
        
        logger.info(f"✅ Client trouvé: {client_info['nom']}")
        
        logger.info(f"🔍 Recherche de {len(produits_list)} produit(s)")
        produits_info = find_produits(produits_list, entreprise_id)
        
        if not produits_info or len(produits_info) == 0:
            send_produits_not_found(from_number, produits_list, user)
            return
        
        logger.info(f"✅ {len(produits_info)} produit(s) trouvé(s)")
        
        # ÉTAPE 1: DEMANDER CONFIRMATION CLIENT
        cache_key = f"pending_devis_step1_{from_number}_{user.id}"
        cache.set(cache_key, {
            "client_info": client_info,
            "produits_info": produits_info,
            "entreprise_id": entreprise_id,
            "step": "confirm_client"
        }, timeout=600)
        
        send_client_confirmation_request(from_number, client_info, user)
        
        return {
            "status": "pending_client_confirmation",
            "client": client_info,
            "produits": produits_info
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur process_devis_request: {e}")
        logger.exception("Traceback:")
        
        # 🆕 Message d'erreur généré par GPT
        error_msg = msg_gen.generate_error_message(
            str(e)[:150],
            "Traitement de la demande de devis"
        )
        _send_whatsapp_message(from_number, error_msg)

# ========================================
# 🤖 EXTRACTION INTELLIGENTE AVEC AZURE OPENAI
# ========================================

def extract_devis_info_with_ai(message_text):
    """
    🤖 Utilise Azure OpenAI pour extraire intelligemment:
    - Si c'est une demande de devis
    - L'identifiant du client (nom, ICE, email, téléphone)
    - La liste des produits avec quantités
    
    Returns:
        {
            "is_devis_request": bool,
            "client_identifier": str,
            "produits": [
                {"nom": str, "quantite": int},
                ...
            ]
        }
    """
    try:
        system_prompt = """Tu es un assistant spécialisé dans l'extraction d'informations pour créer des devis commerciaux.

Ta tâche est d'analyser un message WhatsApp et d'extraire:
1. Si c'est une demande de devis (mots-clés: devis, quote, estimation, créer facture, etc.)
2. L'identifiant du client (nom, société, ICE, email, téléphone)
3. La liste des produits avec leurs quantités

RÈGLES IMPORTANTES:
- Si le message ne concerne PAS un devis, retourne is_devis_request: false
- L'identifiant client peut être: un nom, une société, un ICE, un email ou un téléphone
- IMPORTANT: Retire les mots génériques "client", "société", "entreprise" du nom client
- Les quantités par défaut sont 1 si non spécifiées
- Normalise les noms de produits (garde les références, mets en minuscules sauf les codes)
- Extrais TOUS les produits mentionnés
- Garde les références produits exactes (ref-123, SKU-456, etc.)

Réponds UNIQUEMENT en JSON valide, sans texte additionnel.

Format de réponse:
{
  "is_devis_request": true/false,
  "client_identifier": "nom du client ou ICE ou email",
  "produits": [
    {"nom": "nom du produit", "quantite": 10},
    {"nom": "autre produit", "quantite": 5}
  ]
}

EXEMPLES:

Message: "Bonjour, je voudrais un devis pour ABC Corporation avec 10 chaises et 5 tables"
Réponse:
{
  "is_devis_request": true,
  "client_identifier": "ABC Corporation",
  "produits": [
    {"nom": "chaise", "quantite": 10},
    {"nom": "table", "quantite": 5}
  ]
}

Message: "Créer devis client ICE123456789 article ref-chair quantité 15, article ref-desk qté 3"
Réponse:
{
  "is_devis_request": true,
  "client_identifier": "ICE123456789",
  "produits": [
    {"nom": "ref-chair", "quantite": 15},
    {"nom": "ref-desk", "quantite": 3}
  ]
}

Message: "Bonjour comment ça va?"
Réponse:
{
  "is_devis_request": false,
  "client_identifier": null,
  "produits": []
}
"""

        user_prompt = f"""Analyse ce message et extrais les informations pour créer un devis:

MESSAGE:
{message_text}

Réponds UNIQUEMENT avec le JSON."""

        logger.info("🤖 Appel Azure OpenAI...")
        
        response = client_openai.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,
            max_tokens=500,
            response_format={"type": "json_object"}
        )
        
        result_text = response.choices[0].message.content.strip()
        logger.info(f"🤖 Réponse OpenAI: {result_text}")
        
        extracted_data = json.loads(result_text)
        return extracted_data
        
    except json.JSONDecodeError as je:
        logger.error(f"❌ Erreur parsing JSON OpenAI: {je}")
        return None
        
    except Exception as e:
        logger.error(f"❌ Erreur extraction Azure OpenAI: {e}")
        logger.exception("Traceback:")
        return None


# ========================================
# 🔍 RECHERCHE CLIENT & PRODUITS
# ========================================

def find_client(client_query, entreprise_id):
    """Recherche un client dans la base de données"""
    try:
        from core.models.models_tables import Clients
        
        logger.info(f"🔍 Recherche client: {client_query}")
        
        client_query_clean = client_query.strip()
        
        client = Clients.objects.filter(
            Q(entreprise_id=entreprise_id) &
            (
                Q(nom__icontains=client_query_clean) |
                Q(societe__icontains=client_query_clean) |
                Q(ice__icontains=client_query_clean) |
                Q(email__icontains=client_query_clean) |
                Q(telephone__icontains=client_query_clean)
            )
        ).first()
        
        if not client:
            logger.warning(f"⚠️ Client non trouvé: {client_query}")
            return None
        
        logger.info(f"✅ Client trouvé: ID={client.id}, Nom={client.nom}")
        
        return {
            "id": client.id,
            "nom": client.nom,
            "email": client.email or "",
            "telephone": client.telephone or "",
            "adresse": client.adresse or "",
            "complement_adresse": client.complement_adresse or "",
            "ville": client.ville or "",
            "code_postal": client.code_postal or "",
            "pays": client.pays or "",
            "ice": client.ice or "",
            "societe": client.societe or ""
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur find_client: {e}")
        logger.exception("Traceback:")
        return None


def find_produits(produits_list, entreprise_id):
    """Recherche les produits dans le stock"""
    try:
        from core.models.models_tables import GsStock
        
        logger.info(f"🔍 Recherche de {len(produits_list)} produit(s)")
        
        produits_info = []
        produits_non_trouves = []
        
        for prod in produits_list:
            nom_recherche = prod['nom'].strip()
            quantite_demandee = prod['quantite']
            
            logger.info(f"🔍 Recherche produit: {nom_recherche} (qté: {quantite_demandee})")
            
            stock = GsStock.objects.filter(
                Q(id_entreprise=entreprise_id) &
                Q(actif=True) &
                (
                    Q(nom__icontains=nom_recherche) |
                    Q(ref__icontains=nom_recherche)
                )
            ).first()
            
            if not stock:
                logger.warning(f"⚠️ Produit non trouvé: {nom_recherche}")
                produits_non_trouves.append(nom_recherche)
                continue
            
            stock_disponible = (stock.stock_actuel or 0) - (stock.stock_reserve or 0)
            
            if stock_disponible < quantite_demandee:
                logger.warning(
                    f"⚠️ Stock insuffisant pour {stock.nom}: "
                    f"dispo={stock_disponible}, demandé={quantite_demandee}"
                )
            
            logger.info(f"✅ Produit trouvé: {stock.nom} (ID: {stock.id_stock})")
            
            # ✅ CORRECTION: Utiliser getattr() avec valeur par défaut
            produits_info.append({
                "id_stock": stock.id_stock,
                "ref": stock.ref or "",
                "nom": stock.nom,
                "description": getattr(stock, 'description', stock.nom) or stock.nom,  # ✅ Fallback sur nom
                "prix_vente": float(stock.prix_vente_moyen or 0),
                "tva": float(stock.tva or 20),
                "unite": getattr(stock, 'unite', 'unité'),  # ✅ Valeur par défaut "unité"
                "quantite": quantite_demandee,
                "stock_disponible": stock_disponible,
                "stock_suffisant": stock_disponible >= quantite_demandee
            })
        
        if produits_non_trouves:
            logger.warning(f"⚠️ Produits non trouvés: {', '.join(produits_non_trouves)}")
        
        return produits_info
        
    except Exception as e:
        logger.error(f"❌ Erreur find_produits: {e}")
        logger.exception("Traceback:")
        return []


# ========================================
# 📝 CONFIRMATION EN 2 ÉTAPES
# ========================================

def process_devis_confirmation(user, from_number, confirmation):
    """Traite la confirmation en 2 étapes (client puis produits)"""
    try:
        cache_key_step1 = f"pending_devis_step1_{from_number}_{user.id}"
        cache_key_step2 = f"pending_devis_step2_{from_number}_{user.id}"
        
        pending_step1 = cache.get(cache_key_step1)
        pending_step2 = cache.get(cache_key_step2)
        
        # 🔹 ÉTAPE 1: Confirmation du CLIENT
        if pending_step1 and pending_step1.get("step") == "confirm_client":
            logger.info("📍 Étape 1 - Confirmation CLIENT")
            
            if confirmation.upper() not in ['OUI', 'YES', 'CONFIRMER', 'OK']:
                logger.info("❌ Client refusé - annulation")
                cache.delete(cache_key_step1)
                _send_whatsapp_message(
                    from_number,
                    "❌ Création de devis annulée.\n\n"
                    "💡 Pour recommencer, envoyez une nouvelle demande de devis."
                )
                return
            
            logger.info("✅ Client confirmé - passage étape 2")
            
            cache.set(cache_key_step2, {
                "client_info": pending_step1["client_info"],
                "produits_info": pending_step1["produits_info"],
                "entreprise_id": pending_step1["entreprise_id"],
                "step": "confirm_produits"
            }, timeout=600)
            
            cache.delete(cache_key_step1)
            
            send_produits_confirmation_request(
                from_number, 
                pending_step1["produits_info"],
                pending_step1["client_info"],
                user
            )
            return
        
        # 🔹 ÉTAPE 2: Confirmation des PRODUITS
        elif pending_step2 and pending_step2.get("step") == "confirm_produits":
            logger.info("📍 Étape 2 - Confirmation PRODUITS")
            
            if confirmation.upper() not in ['OUI', 'YES', 'CONFIRMER', 'OK']:
                logger.info("❌ Produits refusés - annulation")
                cache.delete(cache_key_step2)
                _send_whatsapp_message(
                    from_number,
                    "❌ Création de devis annulée.\n\n"
                    "💡 Pour recommencer avec d'autres produits, envoyez une nouvelle demande."
                )
                return
            
            logger.info("✅ Produits confirmés - création du devis")
            
            result = create_devis_from_whatsapp(
                client_info=pending_step2["client_info"],
                produits_info=pending_step2["produits_info"],
                entreprise_id=pending_step2["entreprise_id"],
                user=user,
                from_number=from_number
            )
            
            cache.delete(cache_key_step2)
            
            logger.info(f"✅ Devis créé avec succès: {result.get('devis_id')}")
            return
        
        # ❌ Aucune confirmation en attente
        else:
            logger.warning("⚠️ Aucune confirmation de devis en attente")
            _send_whatsapp_message(
                from_number,
                "⚠️ Aucun devis en attente de confirmation.\n\n"
                "💡 Pour créer un devis, envoyez un message comme:\n"
                "'Je veux un devis pour ABC Corp avec 10 chaises'"
            )
            return
        
    except Exception as e:
        logger.error(f"❌ Erreur process_devis_confirmation: {e}")
        logger.exception("Traceback:")


def generate_devis_intitule_with_ai(client_info, produits_info, message_context=None):
    """
    Génère un intitulé de devis personnalisé avec OpenAI
    """
    try:
        if not client_openai:
            logger.warning("⚠️ OpenAI non disponible, utilisation d'intitulé par défaut")
            return f"Devis pour {client_info.get('nom', 'Client')}"
        
        # Préparer le prompt
        system_prompt = """Tu es un assistant commercial qui crée des intitulés professionnels pour des devis.
        
        Règles:
        1. Crée un intitulé court et professionnel (max 80 caractères)
        2. Mentionne le client ou sa société
        3. Inclus les principaux produits/services si pertinent
        4. Adapte le ton au contexte commercial
        
        Formats d'exemples:
        - "Devis chaises et tables - Société ABC"
        - "Proposition commerciale : Solutions IT pour TechCorp"
        - "Devis travaux aménagement bureau - Client Dupont"
        - "Offre équipement informatique - Entreprise XYZ"
        
        Réponds UNIQUEMENT avec l'intitulé, sans guillemets, sans formatage."""
        
        # Récupérer les noms des produits
        produits_noms = [p.get('nom', '') for p in produits_info[:3]]  # 3 premiers produits max
        
        user_prompt = f"""Crée un intitulé professionnel pour un devis avec ces informations:

CLIENT: {client_info.get('nom', '')} 
SOCIÉTÉ: {client_info.get('societe', '')}
PRODUITS: {', '.join(produits_noms) if produits_noms else 'Non spécifié'}
NOMBRE DE PRODUITS: {len(produits_info)}

Contexte du message client: {message_context or 'Non spécifié'}

Crée un intitulé clair et professionnel."""
        
        logger.info("🤖 Génération d'intitulé avec OpenAI...")
        
        response = client_openai.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=100
        )
        
        intitule = response.choices[0].message.content.strip()
        
        # Nettoyer le résultat
        intitule = re.sub(r'["\']', '', intitule)  # Enlever les guillemets
        intitule = intitule[:80]  # Limiter à 80 caractères
        
        logger.info(f"✅ Intitulé généré: {intitule}")
        return intitule
        
    except Exception as e:
        logger.error(f"❌ Erreur génération intitulé: {e}")
        # Fallback: intitulé par défaut
        fallback = f"Devis {client_info.get('nom', 'Client')}"
        if produits_info:
            first_product = produits_info[0].get('nom', '')
            fallback = f"Devis {first_product} - {client_info.get('nom', 'Client')}"
        return fallback[:80]
    

# ========================================
# 💾 GÉNÉRATION NUMÉRO DEVIS
# ========================================


def generate_next_devis_numero(entreprise_id):
    """
    Génère le prochain numéro de devis en respectant le format existant
    
    Formats supportés:
    - DEV-00001, DEV-00002, etc.
    - DV-2025-001, DV-2025-002, etc.
    - DEVIS-2025-001
    - 2025/001, 2025/002, etc.
    - Tout autre format avec incrément numérique
    """
    from core.models.models_tables import Devis
    from datetime import datetime
    
    # Récupérer le dernier devis de l'entreprise
    last_devis = Devis.objects.filter(
        entreprise_0_id=entreprise_id
    ).order_by('-id').first()
    
    if not last_devis or not last_devis.numero:
        # Pas de devis existant, utiliser format par défaut
        current_year = datetime.now().year
        return f"DEV-{current_year}-00001"
    
    last_numero = last_devis.numero
    logger.info(f"📋 Dernier numéro de devis: {last_numero}")
    
    # ✅ Détecter et extraire le format
    # Pattern 1: DEV-00001, DV-00001, DEVIS-00001
    pattern1 = r'^([A-Z]+)-(\d+)$'
    match1 = re.match(pattern1, last_numero)
    if match1:
        prefix = match1.group(1)
        number = int(match1.group(2))
        new_number = number + 1
        # Conserver le même nombre de zéros
        width = len(match1.group(2))
        nouveau_numero = f"{prefix}-{new_number:0{width}d}"
        logger.info(f"✅ Format détecté: {prefix}-XXXXX → {nouveau_numero}")
        return nouveau_numero
    
    # Pattern 2: DEV-2025-001, DV-2025-001, DEVIS-2025-001
    pattern2 = r'^([A-Z]+)-(\d{4})-(\d+)$'
    match2 = re.match(pattern2, last_numero)
    if match2:
        prefix = match2.group(1)
        year = match2.group(2)
        number = int(match2.group(3))
        current_year = str(datetime.now().year)
        
        # Si l'année a changé, réinitialiser à 1
        if year != current_year:
            nouveau_numero = f"{prefix}-{current_year}-001"
        else:
            new_number = number + 1
            width = len(match2.group(3))
            nouveau_numero = f"{prefix}-{current_year}-{new_number:0{width}d}"
        
        logger.info(f"✅ Format détecté: {prefix}-YYYY-XXX → {nouveau_numero}")
        return nouveau_numero
    
    # Pattern 3: 2025/001, 2025/002
    pattern3 = r'^(\d{4})/(\d+)$'
    match3 = re.match(pattern3, last_numero)
    if match3:
        year = match3.group(1)
        number = int(match3.group(2))
        current_year = str(datetime.now().year)
        
        if year != current_year:
            nouveau_numero = f"{current_year}/001"
        else:
            new_number = number + 1
            width = len(match3.group(2))
            nouveau_numero = f"{current_year}/{new_number:0{width}d}"
        
        logger.info(f"✅ Format détecté: YYYY/XXX → {nouveau_numero}")
        return nouveau_numero
    
    # Pattern 4: Format personnalisé avec séparateur et nombre
    pattern4 = r'^(.+?[^\d])(\d+)$'
    match4 = re.match(pattern4, last_numero)
    if match4:
        prefix = match4.group(1)
        number = int(match4.group(2))
        new_number = number + 1
        width = len(match4.group(2))
        nouveau_numero = f"{prefix}{new_number:0{width}d}"
        logger.info(f"✅ Format personnalisé détecté: {prefix}XXX → {nouveau_numero}")
        return nouveau_numero
    
    # Fallback: ajouter -1, -2, etc.
    logger.warning(f"⚠️ Format non reconnu: {last_numero}, utilisation du fallback")
    nouveau_numero = f"{last_numero}-1"
    return nouveau_numero
# ========================================
# 💾 CRÉATION DU DEVIS
# ========================================

def create_devis_from_whatsapp(client_info, produits_info, entreprise_id, user, from_number, original_message=None):
    """Crée un devis avec les infos récupérées et génère le PDF"""
    try:
        from Facturations.Devis.views.create_devis import create_devis_service
        from core.models.models_tables import Devis
        from django.db import transaction
        
        logger.info("📝 Création du devis...")
        
        logger.info("🤖 Génération de l'intitulé du devis...")
        intitule_devis = generate_devis_intitule_with_ai(
            client_info, 
            produits_info,
            message_context=original_message
        )
        logger.info(f"✅ Intitulé généré: {intitule_devis}")
        
        # Générer numéro de devis
        numero_devis = generate_next_devis_numero(entreprise_id)
        logger.info(f"✅ Numéro de devis généré: {numero_devis}")
        
        # Préparer les items
        items = []
        sous_total_ht = 0
        
        for prod in produits_info:
            prix_unit = prod['prix_vente']
            quantite = prod['quantite']
            tva_taux = prod['tva']
            
            montant_ht = prix_unit * quantite
            montant_tva = montant_ht * (tva_taux / 100)
            montant_ttc = montant_ht + montant_tva
            
            items.append({
                "id_stock": prod['id_stock'],
                "reference": prod['ref'],
                "designation": prod['nom'],
                "description": prod['nom'],
                "quantity": quantite,
                "unit": prod.get('unite', 'unité'),
                "price": prix_unit,
                "unitPrice": prix_unit,
                "tva": tva_taux,
                "montant_ht": montant_ht,
                "amountHT": montant_ht,
                "montant_tva": montant_tva,
                "montant_ttc": montant_ttc
            })
            
            sous_total_ht += montant_ht
        
        # Calculer totaux
        remise_global = 0
        montant_ht = sous_total_ht - remise_global
        montant_tva = sum(item['montant_tva'] for item in items)
        montant_ttc = montant_ht + montant_tva
        
        # Données du devis
        devis_data = {
            "entreprise_id": entreprise_id,
            "numero": numero_devis,
            "client_name": client_info['nom'],
            "client_address": client_info['adresse'],
            "client_complement": client_info['complement_adresse'],
            "client_postalcode": client_info['code_postal'],
            "client_city": client_info['ville'],
            "client_country": client_info['pays'],
            "client_ice": client_info['ice'],
            "client_telephone": client_info['telephone'],
            "date": date.today(),
            "intitule": intitule_devis,
            "type": "devis",
            "reglement": "Virement bancaire",
            "remise": 0,
            "sous_total_ht": sous_total_ht,
            "remise_global": remise_global,
            "montant_ht": montant_ht,
            "montant_ttc": montant_ttc,
            "statut": "Brouillon",
            "items": items,
            "logo": None
        }
        
        # Créer le devis
        with transaction.atomic():
            devis = create_devis_service(devis_data, user.id)
        
        logger.info(f"✅ Devis créé: {devis.numero} (ID: {devis.id})")
        
        # Générer le PDF et l'envoyer via WhatsApp
        try:
            # Envoyer message de confirmation immédiate
            send_devis_processing(from_number, devis, user)
            
            from Facturations.Devis.tasks import generate_devis_pdf_task
            
            # 🆕 CHOIX: Mode synchrone ou asynchrone
            USE_CELERY = True  # ✅ Mettre True car Celery est lancé
            
            if USE_CELERY:
                # Mode asynchrone avec Celery
                task = generate_devis_pdf_task.delay(devis.id, user.id, entreprise_id)
                logger.info(f"📄 Génération PDF lancée - Task ID: {task.id}")
                
                # Lancer tâche d'attente
                send_devis_pdf_when_ready.apply_async(
                    args=(
                        task.id,
                        from_number,
                        devis.id,
                        devis.numero,
                        client_info['nom'],
                        len(produits_info),
                        float(devis.montant_ttc),
                        produits_info
                    ),
                    countdown=5
                )
            else:
                # Mode synchrone - attente directe
                logger.info("📄 Mode synchrone - génération PDF immédiate")
                
                # Appeler la fonction de génération directement
                task_result = generate_devis_pdf_task.apply(
                    args=(devis.id, user.id, entreprise_id)
                )
                
                pdf_result = task_result.result
                logger.info(f"📦 Résultat PDF: {pdf_result}")
                
                if pdf_result and pdf_result.get('success'):
                    pdf_url = pdf_result.get('pdf_url')
                    
                    if pdf_url:
                        logger.info(f"✅ URL PDF récupérée: {pdf_url}")
                        
                        # Envoyer le PDF via WhatsApp
                        from whatsapp.services import WhatsappService
                        whatsapp_service = WhatsappService()
                        
                        receipt = whatsapp_service.send_quote_pdf(
                            recipient_number=from_number,
                            customer_name=client_info['nom'],
                            pdf_url=pdf_url,
                            quote_number=devis.numero
                        )
                        
                        if receipt:
                            logger.info(f"✅ PDF envoyé - Message ID: {receipt.message_id}")
                            send_devis_success(from_number, devis, produits_info, user, pdf_status="sent", pdf_url=pdf_url)
                        else:
                            logger.error("❌ Échec envoi PDF")
                            send_devis_success(from_number, devis, produits_info, user, pdf_status="failed", pdf_url=pdf_url)
                    else:
                        logger.error("❌ URL PDF non trouvée")
                        send_devis_success(from_number, devis, produits_info, user, pdf_status="failed", pdf_url=None)
                else:
                    logger.error(f"❌ Génération PDF échouée: {pdf_result.get('error') if pdf_result else 'Aucun résultat'}")
                    send_devis_success(from_number, devis, produits_info, user, pdf_status="failed", pdf_url=None)
            
        except Exception as pdf_error:
            logger.error(f"⚠️ Erreur génération PDF: {pdf_error}")
            logger.exception("Traceback:")
            send_devis_success(from_number, devis, produits_info, user, pdf_status="failed", pdf_url=None)
        
        return {
            "status": "success",
            "devis_id": devis.id,
            "devis_numero": devis.numero,
            "montant_ttc": float(devis.montant_ttc)
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur create_devis_from_whatsapp: {e}")
        logger.exception("Traceback:")
        
        _send_whatsapp_message(
            from_number,
            f"❌ Erreur lors de la création du devis.\n\n"
            f"Erreur: {str(e)[:150]}\n\n"
            f"Veuillez réessayer ou contacter le support."
        )
        raise


# ========================================
# 📱 TÂCHES CELERY - ENVOI PDF
# ========================================

@shared_task(bind=True, name='whatsapp.send_devis_pdf_when_ready')
def send_devis_pdf_when_ready(self, pdf_task_id, from_number, devis_id, devis_numero, 
                                client_name, produits_count, montant_ttc, produits_info):
    """
    🆕 Tâche qui attend que le PDF soit généré puis l'envoie via WhatsApp
    """
    try:
        from celery.result import AsyncResult
        
        logger.info(f"⏳ Attente génération PDF - Task ID: {pdf_task_id}")
        
        # Récupérer le résultat de la tâche de génération PDF
        pdf_task_result = AsyncResult(pdf_task_id)
        
        # Attendre maximum 60 secondes
        max_wait = 60
        waited = 0
        
        while not pdf_task_result.ready() and waited < max_wait:
            import time
            time.sleep(2)
            waited += 2
            logger.info(f"⏳ Attente PDF... {waited}s")
        
        if not pdf_task_result.ready():
            logger.error(f"❌ Timeout: PDF non généré après {max_wait}s")
            send_devis_success(
                from_number, None, produits_info, None,
                pdf_status="failed", pdf_url=None,
                devis_data={
                    'numero': devis_numero,
                    'client_name': client_name,
                    'montant_ttc': montant_ttc,
                    'date': datetime.now()
                }
            )
            return
        
        # Récupérer le résultat
        pdf_result = pdf_task_result.result
        
        logger.info(f"📦 Résultat PDF reçu: {pdf_result}")
        
        # Vérifier si la génération a réussi
        if not pdf_result or not pdf_result.get('success'):
            logger.error(f"❌ Génération PDF échouée: {pdf_result.get('error') if pdf_result else 'Aucun résultat'}")
            send_devis_success(
                from_number, None, produits_info, None,
                pdf_status="failed", pdf_url=None,
                devis_data={
                    'numero': devis_numero,
                    'client_name': client_name,
                    'montant_ttc': montant_ttc,
                    'date': datetime.now()
                }
            )
            return
        
        pdf_url = pdf_result.get('pdf_url')
        
        if not pdf_url:
            logger.error("❌ URL du PDF non trouvée dans le résultat")
            send_devis_success(
                from_number, None, produits_info, None,
                pdf_status="failed", pdf_url=None,
                devis_data={
                    'numero': devis_numero,
                    'client_name': client_name,
                    'montant_ttc': montant_ttc,
                    'date': datetime.now()
                }
            )
            return
        
        logger.info(f"✅ URL PDF récupérée: {pdf_url}")
        
        # Récupérer le devis depuis la base
        from core.models.models_tables import Devis
        devis = Devis.objects.filter(id=devis_id).first()
        
        # Envoyer le PDF via WhatsApp
        from whatsapp.services import WhatsappService
        whatsapp_service = WhatsappService()
        
        logger.info(f"📤 Envoi du PDF via WhatsApp...")
        
        receipt = whatsapp_service.send_quote_pdf(
            recipient_number=from_number,
            customer_name=client_name,
            pdf_url=pdf_url,
            quote_number=devis_numero
        )
        
        if receipt:
            logger.info(f"✅ PDF devis envoyé via WhatsApp - Message ID: {receipt.message_id}")
            send_devis_success(from_number, devis, produits_info, None, pdf_status="sent", pdf_url=pdf_url)
        else:
            logger.error("❌ Échec envoi PDF via WhatsApp")
            send_devis_success(from_number, devis, produits_info, None, pdf_status="failed", pdf_url=pdf_url)
        
        return {
            "success": True,
            "message_id": receipt.message_id if receipt else None,
            "pdf_url": pdf_url
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur send_devis_pdf_when_ready: {e}")
        logger.exception("Traceback:")
        
        # En cas d'erreur, envoyer quand même un message
        send_devis_success(
            from_number, None, produits_info, None,
            pdf_status="failed", pdf_url=None,
            devis_data={
                'numero': devis_numero,
                'client_name': client_name,
                'montant_ttc': montant_ttc,
                'date': datetime.now()
            }
        )
        
        return {"success": False, "error": str(e)}


@shared_task(bind=True, name='whatsapp.send_devis_pdf_to_whatsapp')
def send_devis_pdf_to_whatsapp(self, pdf_result, from_number, devis_id, devis_numero, 
                                client_name, produits_count, montant_ttc, produits_info):
    """
    ⚠️ DEPRECATED - Utilisé comme fallback si le callback Celery fonctionne
    Tâche Celery pour envoyer le PDF du devis via WhatsApp après génération
    """
    try:
        logger.info(f"📄 [DEPRECATED] Envoi PDF devis {devis_numero} via WhatsApp à {from_number}")
        logger.info(f"📦 Résultat PDF: {pdf_result}")
        
        if not pdf_result or not pdf_result.get('success'):
            logger.error(f"❌ Génération PDF échouée: {pdf_result.get('error')}")
            send_devis_success(
                from_number, None, produits_info, None,
                pdf_status="failed", pdf_url=None,
                devis_data={
                    'numero': devis_numero,
                    'client_name': client_name,
                    'montant_ttc': montant_ttc,
                    'date': datetime.now()
                }
            )
            return
        
        pdf_url = pdf_result.get('pdf_url')
        
        if not pdf_url:
            logger.error("❌ URL du PDF non trouvée")
            send_devis_success(
                from_number, None, produits_info, None,
                pdf_status="failed", pdf_url=None,
                devis_data={
                    'numero': devis_numero,
                    'client_name': client_name,
                    'montant_ttc': montant_ttc,
                    'date': datetime.now()
                }
            )
            return
        
        logger.info(f"✅ URL PDF: {pdf_url}")
        
        from core.models.models_tables import Devis
        devis = Devis.objects.filter(id=devis_id).first()
        
        from whatsapp.services import WhatsappService
        whatsapp_service = WhatsappService()
        
        receipt = whatsapp_service.send_quote_pdf(
            recipient_number=from_number,
            customer_name=client_name,
            pdf_url=pdf_url,
            quote_number=devis_numero
        )
        
        if receipt:
            logger.info(f"✅ PDF devis envoyé via WhatsApp - Message ID: {receipt.message_id}")
            send_devis_success(from_number, devis, produits_info, None, pdf_status="sent", pdf_url=pdf_url)
        else:
            logger.error("❌ Échec envoi PDF via WhatsApp")
            send_devis_success(from_number, devis, produits_info, None, pdf_status="failed", pdf_url=pdf_url)
        
        return {
            "success": True,
            "message_id": receipt.message_id if receipt else None,
            "pdf_url": pdf_url
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur send_devis_pdf_to_whatsapp: {e}")
        logger.exception("Traceback:")
        return {"success": False, "error": str(e)}


# ========================================
# 📱 MESSAGES WHATSAPP
# ========================================

def send_devis_processing(from_number, devis, user):
    """🆕 Message pendant le traitement via GPT"""
    message = msg_gen.generate_devis_processing_message(
        devis.numero,
        devis.client_name,
        float(devis.montant_ttc)
    )
    _send_whatsapp_message(from_number, message)


def send_devis_help(from_number, user):
    """🆕 Envoie l'aide pour créer un devis via GPT"""
    user_name = f"{user.first_name} {user.last_name}".strip() or user.email
    message = msg_gen.generate_devis_help_message(user_name)
    _send_whatsapp_message(from_number, message)



def send_client_not_found(from_number, client_query, user):
    """🆕 Client non trouvé - message généré par GPT"""
    user_name = f"{user.first_name} {user.last_name}".strip() or user.email
    message = msg_gen.generate_client_not_found_message(client_query, user_name)
    _send_whatsapp_message(from_number, message)


def send_produits_not_found(from_number, produits, user):
    """🆕 Produits non trouvés - message généré par GPT"""
    user_name = f"{user.first_name} {user.last_name}".strip() or user.email
    message = msg_gen.generate_produits_not_found_message(produits, user_name)
    _send_whatsapp_message(from_number, message)


def send_client_confirmation_request(from_number, client_info, user):
    """🆕 ÉTAPE 1: Demande confirmation CLIENT via GPT"""
    message = msg_gen.generate_confirm_client_message(client_info)
    _send_whatsapp_message(from_number, message)


def send_produits_confirmation_request(from_number, produits_info, client_info, user):
    """🆕 ÉTAPE 2: Demande confirmation PRODUITS via GPT"""
    total_ht = sum(p['prix_vente'] * p['quantite'] for p in produits_info)
    total_tva = sum(p['prix_vente'] * p['quantite'] * p['tva'] / 100 for p in produits_info)
    total_ttc = total_ht + total_tva
    
    message = msg_gen.generate_confirm_produits_message(
        client_info['nom'],
        produits_info,
        total_ht,
        total_tva,
        total_ttc
    )
    _send_whatsapp_message(from_number, message)



def send_devis_success(from_number, devis, produits_info, user, pdf_status="sent", pdf_url=None, devis_data=None):
    """🆕 Confirmation de création réussie via GPT"""
    
    # Préparer les données du devis
    if not devis and devis_data:
        devis_dict = {
            'numero': devis_data.get('numero'),
            'client_name': devis_data.get('client_name'),
            'montant_ttc': devis_data.get('montant_ttc'),
            'date': devis_data.get('date')
        }
    else:
        devis_dict = {
            'numero': devis.numero,
            'client_name': devis.client_name,
            'montant_ttc': float(devis.montant_ttc),
            'date': devis.date
        }
    
    # Vérifier les stocks limités
    stocks_warning = None
    if produits_info:
        stocks_limites = [p for p in produits_info if not p.get('stock_suffisant', True)]
        if stocks_limites:
            stocks_warning = ", ".join([
                f"{p['nom']} (stock: {p.get('stock_disponible', 0)})" 
                for p in stocks_limites
            ])
    
    message = msg_gen.generate_devis_success_message(
        devis_dict,
        produits_info or [],
        pdf_status,
        stocks_warning
    )
    _send_whatsapp_message(from_number, message)
