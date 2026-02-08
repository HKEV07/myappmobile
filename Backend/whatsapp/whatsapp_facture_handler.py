# whatsapp/whatsapp_facture_handler.py
"""
🤖 Module de gestion intelligente des factures via WhatsApp avec Azure OpenAI
Extraction automatique du client et des produits pour créer des factures
"""

import logging
import json
import os
import re
from datetime import datetime, date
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
# 🎯 TRAITEMENT DEMANDE FACTURE
# ========================================

def process_facture_request(user, from_number, message_text, entreprise_id):
    """
    🎯 Point d'entrée pour traiter une demande de facture avec extraction intelligente
    """
    try:
        logger.info(f"📄 Traitement demande facture: {message_text}")
        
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
        extracted_data = extract_facture_info_with_ai(message_text)
        
        if not extracted_data or not extracted_data.get('is_facture_request'):
            logger.warning("⚠️ Ce n'est pas une demande de facture")
            send_facture_help(from_number, user)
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
        cache_key = f"pending_facture_step1_{from_number}_{user.id}"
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
        logger.error(f"❌ Erreur process_facture_request: {e}")
        logger.exception("Traceback:")
        
        # 🆕 Message d'erreur généré par GPT
        error_msg = msg_gen.generate_error_message(
            str(e)[:150],
            "Traitement de la demande de facture"
        )
        _send_whatsapp_message(from_number, error_msg)


# ========================================
# 🤖 EXTRACTION INTELLIGENTE AVEC AZURE OPENAI
# ========================================

def extract_facture_info_with_ai(message_text):
    """
    🤖 Utilise Azure OpenAI pour extraire intelligemment:
    - Si c'est une demande de facture
    - L'identifiant du client (nom, ICE, email, téléphone)
    - La liste des produits avec quantités
    """
    try:
        system_prompt = """Tu es un assistant spécialisé dans l'extraction d'informations pour créer des factures commerciales.

Ta tâche est d'analyser un message WhatsApp et d'extraire:
1. Si c'est une demande de facture (mots-clés: facture, invoice, facturation, créer facture, etc.)
2. L'identifiant du client (nom, société, ICE, email, téléphone)
3. La liste des produits avec leurs quantités

RÈGLES IMPORTANTES:
- Si le message ne concerne PAS une facture, retourne is_facture_request: false
- L'identifiant client peut être: un nom, une société, un ICE, un email ou un téléphone
- IMPORTANT: Retire les mots génériques "client", "société", "entreprise" du nom client
- Les quantités par défaut sont 1 si non spécifiées
- Normalise les noms de produits (garde les références, mets en minuscules sauf les codes)
- Extrais TOUS les produits mentionnés
- Garde les références produits exactes (ref-123, SKU-456, etc.)

Réponds UNIQUEMENT en JSON valide, sans texte additionnel.

Format de réponse:
{
  "is_facture_request": true/false,
  "client_identifier": "nom du client ou ICE ou email",
  "produits": [
    {"nom": "nom du produit", "quantite": 10},
    {"nom": "autre produit", "quantite": 5}
  ]
}

EXEMPLES:

Message: "Je voudrais une facture pour ABC Corporation avec 10 chaises et 5 tables"
Réponse:
{
  "is_facture_request": true,
  "client_identifier": "ABC Corporation",
  "produits": [
    {"nom": "chaise", "quantite": 10},
    {"nom": "table", "quantite": 5}
  ]
}

Message: "Créer facture client ICE123456789 article ref-chair quantité 15"
Réponse:
{
  "is_facture_request": true,
  "client_identifier": "ICE123456789",
  "produits": [
    {"nom": "ref-chair", "quantite": 15}
  ]
}

Message: "Bonjour, comment obtenir un devis?"
Réponse:
{
  "is_facture_request": false,
  "client_identifier": null,
  "produits": []
}
"""

        user_prompt = f"""Analyse ce message et extrais les informations pour créer une facture:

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
            
            # ✅ Utiliser getattr() avec valeur par défaut
            produits_info.append({
                "id_stock": stock.id_stock,
                "ref": stock.ref or "",
                "nom": stock.nom,
                "description": getattr(stock, 'description', stock.nom) or stock.nom,
                "prix_vente": float(stock.prix_vente_moyen or 0),
                "tva": float(stock.tva or 20),
                "unite": getattr(stock, 'unite', 'unité'),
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

def process_facture_confirmation(user, from_number, confirmation):
    """Traite la confirmation en 2 étapes (client puis produits)"""
    try:
        cache_key_step1 = f"pending_facture_step1_{from_number}_{user.id}"
        cache_key_step2 = f"pending_facture_step2_{from_number}_{user.id}"
        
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
                    "❌ Création de facture annulée.\n\n"
                    "💡 Pour recommencer, envoyez une nouvelle demande de facture."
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
                    "❌ Création de facture annulée.\n\n"
                    "💡 Pour recommencer avec d'autres produits, envoyez une nouvelle demande."
                )
                return
            
            logger.info("✅ Produits confirmés - création de la facture")
            
            result = create_facture_from_whatsapp(
                client_info=pending_step2["client_info"],
                produits_info=pending_step2["produits_info"],
                entreprise_id=pending_step2["entreprise_id"],
                user=user,
                from_number=from_number
            )
            
            cache.delete(cache_key_step2)
            
            logger.info(f"✅ Facture créée avec succès: {result.get('facture_id')}")
            return
        
        # ❌ Aucune confirmation en attente
        else:
            logger.warning("⚠️ Aucune confirmation de facture en attente")
            _send_whatsapp_message(
                from_number,
                "⚠️ Aucune facture en attente de confirmation.\n\n"
                "💡 Pour créer une facture, envoyez un message comme:\n"
                "'Je veux une facture pour ABC Corp avec 10 chaises'"
            )
            return
        
    except Exception as e:
        logger.error(f"❌ Erreur process_facture_confirmation: {e}")
        logger.exception("Traceback:")


def generate_facture_intitule_with_ai(client_info, produits_info, message_context=None):
    """
    Génère un intitulé de facture personnalisé avec OpenAI
    """
    try:
        if not client_openai:
            logger.warning("⚠️ OpenAI non disponible, utilisation d'intitulé par défaut")
            return f"Facture pour {client_info.get('nom', 'Client')}"
        
        # Préparer le prompt
        system_prompt = """Tu es un assistant commercial qui crée des intitulés professionnels pour des factures.
        
        Règles:
        1. Crée un intitulé court et professionnel (max 80 caractères)
        2. Mentionne le client ou sa société
        3. Inclus les principaux produits/services si pertinent
        4. Adapte le ton au contexte commercial
        
        Formats d'exemples:
        - "Facture chaises et tables - Société ABC"
        - "Facturation : Solutions IT pour TechCorp"
        - "Facture travaux aménagement bureau - Client Dupont"
        - "Facturation équipement informatique - Entreprise XYZ"
        
        Réponds UNIQUEMENT avec l'intitulé, sans guillemets, sans formatage."""
        
        # Récupérer les noms des produits
        produits_noms = [p.get('nom', '') for p in produits_info[:3]]  # 3 premiers produits max
        
        user_prompt = f"""Crée un intitulé professionnel pour une facture avec ces informations:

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
        intitule = re.sub(r'["\']', '', intitule)
        intitule = intitule[:80]
        
        logger.info(f"✅ Intitulé généré: {intitule}")
        return intitule
        
    except Exception as e:
        logger.error(f"❌ Erreur génération intitulé: {e}")
        fallback = f"Facture {client_info.get('nom', 'Client')}"
        if produits_info:
            first_product = produits_info[0].get('nom', '')
            fallback = f"Facture {first_product} - {client_info.get('nom', 'Client')}"
        return fallback[:80]


# ========================================
# 💾 GÉNÉRATION NUMÉRO FACTURE
# ========================================

def generate_next_facture_numero(entreprise_id):
    """
    Génère le prochain numéro de facture en respectant le format existant
    """
    from core.models.models_tables import FacturationFacture
    from datetime import datetime
    
    last_facture = FacturationFacture.objects.filter(
        entreprise_0_id=entreprise_id
    ).order_by('-id').first()
    
    if not last_facture or not last_facture.numero:
        current_year = datetime.now().year
        return f"FAC-{current_year}-00001"
    
    last_numero = last_facture.numero
    logger.info(f"📋 Dernier numéro de facture: {last_numero}")
    
    # Pattern 1: FAC-00001, FC-00001
    pattern1 = r'^([A-Z]+)-(\d+)$'
    match1 = re.match(pattern1, last_numero)
    if match1:
        prefix = match1.group(1)
        number = int(match1.group(2))
        new_number = number + 1
        width = len(match1.group(2))
        nouveau_numero = f"{prefix}-{new_number:0{width}d}"
        logger.info(f"✅ Format détecté: {prefix}-XXXXX → {nouveau_numero}")
        return nouveau_numero
    
    # Pattern 2: FAC-2025-001
    pattern2 = r'^([A-Z]+)-(\d{4})-(\d+)$'
    match2 = re.match(pattern2, last_numero)
    if match2:
        prefix = match2.group(1)
        year = match2.group(2)
        number = int(match2.group(3))
        current_year = str(datetime.now().year)
        
        if year != current_year:
            nouveau_numero = f"{prefix}-{current_year}-001"
        else:
            new_number = number + 1
            width = len(match2.group(3))
            nouveau_numero = f"{prefix}-{current_year}-{new_number:0{width}d}"
        
        logger.info(f"✅ Format détecté: {prefix}-YYYY-XXX → {nouveau_numero}")
        return nouveau_numero
    
    # Pattern 3: 2025/001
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
    
    # Pattern 4: Format personnalisé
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
    
    # Fallback
    logger.warning(f"⚠️ Format non reconnu: {last_numero}, utilisation du fallback")
    nouveau_numero = f"{last_numero}-1"
    return nouveau_numero


# ========================================
# 💾 CRÉATION DE LA FACTURE
# ========================================

def create_facture_from_whatsapp(client_info, produits_info, entreprise_id, user, from_number, original_message=None):
    """Crée une facture avec les infos récupérées et génère le PDF"""
    try:
        from core.models.models_tables import FacturationFacture, GsStock, GsReservationsStock
        from django.db import transaction
        from django.utils import timezone
        from Ventes.services.insert_vente import ventes_insert
        from Achats.services.categorie import get_categorie_id_by_libelle
        
        logger.info("📝 Création de la facture...")
        
        # Vérifier stock disponible
        for prod in produits_info:
            if not prod['stock_suffisant']:
                # 🆕 Message GPT pour stock insuffisant
                error_msg = msg_gen.generate_error_message(
                    f"Stock insuffisant pour {prod['nom']}",
                    f"Disponible: {prod['stock_disponible']}, Demandé: {prod['quantite']}"
                )
                _send_whatsapp_message(from_number, error_msg)
                return {"status": "error", "message": "Stock insuffisant"}
        
        logger.info("🤖 Génération de l'intitulé de la facture...")
        intitule_facture = generate_facture_intitule_with_ai(
            client_info, 
            produits_info,
            message_context=original_message
        )
        logger.info(f"✅ Intitulé généré: {intitule_facture}")
        
        # Générer numéro de facture
        numero_facture = generate_next_facture_numero(entreprise_id)
        logger.info(f"✅ Numéro de facture généré: {numero_facture}")
        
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
        
        # Créer la facture avec réservations de stock
        with transaction.atomic():
            facture = FacturationFacture.objects.create(
                numero=numero_facture,
                client_name=client_info['nom'],
                client_address=client_info['adresse'],
                client_complement=client_info['complement_adresse'],
                client_postalcode=client_info['code_postal'],
                client_city=client_info['ville'],
                client_country=client_info['pays'],
                client_ice=client_info['ice'],
                client_telephone=client_info['telephone'],
                date=date.today(),
                intitule=intitule_facture,
                type="Facture",
                reglement="Virement bancaire",
                remise=0,
                sous_total_ht=sous_total_ht,
                remise_global=remise_global,
                montant_ht=montant_ht,
                montant_ttc=montant_ttc,
                statut="En attente",
                items=items,
                entreprise_0_id=entreprise_id,
                created_by=user
            )
            
            # Réserver le stock
            reservations_info = []
            for prod in produits_info:
                id_stock = prod['id_stock']
                quantite = prod['quantite']
                
                stock = GsStock.objects.get(id_stock=id_stock)
                
                reservation = GsReservationsStock.objects.create(
                    id_stock=stock,
                    id_facture=facture.id,
                    quantite_reservee=quantite,
                    statut_reservation="reserve",
                    id_entreprise=entreprise_id,
                    created_by=user.id
                )
                
                stock.stock_reserve = (stock.stock_reserve or 0) + quantite
                stock.save()
                
                reservations_info.append({
                    "id_reservation": reservation.id_reservation,
                    "produit_nom": stock.nom,
                    "quantite_reservee": quantite
                })
        
        logger.info(f"✅ Facture créée: {facture.numero} (ID: {facture.id})")
        
        # Insérer dans les ventes
        categorie_id = get_categorie_id_by_libelle("", entreprise_id)
        ventes_insert({
            "date": timezone.now().strftime("%Y-%m-%d"),
            "id_doc": None,
            "taille": "0 KB",
            "date_facture": facture.date.strftime("%Y-%m-%d"),
            "client": client_info['nom'],
            "numero_facture": numero_facture,
            "categorie_id": categorie_id,
            "ht": float(montant_ht),
            "tva": float(montant_tva),
            "ttc": float(montant_ttc),
        }, entreprise_id)
        
        # Générer le PDF et l'envoyer via WhatsApp
        try:
            send_facture_processing(from_number, facture, user)
            
            from Facturations.Factures.tasks import generate_facture_pdf_task
            
            task = generate_facture_pdf_task.delay(facture.id, user.id, entreprise_id)
            logger.info(f"📄 Génération PDF lancée - Task ID: {task.id}")
            
            send_facture_pdf_when_ready.apply_async(
                args=(
                    task.id,
                    from_number,
                    facture.id,
                    facture.numero,
                    client_info['nom'],
                    len(produits_info),
                    float(facture.montant_ttc),
                    produits_info
                ),
                countdown=5
            )
            
        except Exception as pdf_error:
            logger.error(f"⚠️ Erreur génération PDF: {pdf_error}")
            logger.exception("Traceback:")
            send_facture_success(from_number, facture, produits_info, user, pdf_status="failed", pdf_url=None)
        
        return {
            "status": "success",
            "facture_id": facture.id,
            "facture_numero": facture.numero,
            "montant_ttc": float(facture.montant_ttc),
            "reservations": reservations_info
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur create_facture_from_whatsapp: {e}")
        logger.exception("Traceback:")
        
        # 🆕 Message d'erreur généré par GPT
        error_msg = msg_gen.generate_error_message(
            str(e)[:150],
            "Création de la facture"
        )
        _send_whatsapp_message(from_number, error_msg)
        raise


# ========================================
# 📱 TÂCHES CELERY - ENVOI PDF
# ========================================

@shared_task(bind=True, name='whatsapp.send_facture_pdf_when_ready')
def send_facture_pdf_when_ready(self, pdf_task_id, from_number, facture_id, facture_numero, 
                                client_name, produits_count, montant_ttc, produits_info):
    """Tâche qui attend que le PDF soit généré puis l'envoie via WhatsApp"""
    try:
        from celery.result import AsyncResult
        
        logger.info(f"⏳ Attente génération PDF - Task ID: {pdf_task_id}")
        
        pdf_task_result = AsyncResult(pdf_task_id)
        
        max_wait = 60
        waited = 0
        
        while not pdf_task_result.ready() and waited < max_wait:
            import time
            time.sleep(2)
            waited += 2
            logger.info(f"⏳ Attente PDF... {waited}s")
        
        if not pdf_task_result.ready():
            logger.error(f"❌ Timeout: PDF non généré après {max_wait}s")
            send_facture_success(
                from_number, None, produits_info, None,
                pdf_status="failed", pdf_url=None,
                facture_data={
                    'numero': facture_numero,
                    'client_name': client_name,
                    'montant_ttc': montant_ttc,
                    'date': datetime.now()
                }
            )
            return
        
        pdf_result = pdf_task_result.result
        
        if not pdf_result or not pdf_result.get('success'):
            logger.error(f"❌ Génération PDF échouée")
            send_facture_success(
                from_number, None, produits_info, None,
                pdf_status="failed", pdf_url=None,
                facture_data={
                    'numero': facture_numero,
                    'client_name': client_name,
                    'montant_ttc': montant_ttc,
                    'date': datetime.now()
                }
            )
            return
        
        pdf_url = pdf_result.get('pdf_url')
        
        if not pdf_url:
            logger.error("❌ URL du PDF non trouvée")
            send_facture_success(
                from_number, None, produits_info, None,
                pdf_status="failed", pdf_url=None,
                facture_data={
                    'numero': facture_numero,
                    'client_name': client_name,
                    'montant_ttc': montant_ttc,
                    'date': datetime.now()
                }
            )
            return
        
        logger.info(f"✅ URL PDF récupérée: {pdf_url}")
        
        from core.models.models_tables import FacturationFacture
        facture = FacturationFacture.objects.filter(id=facture_id).first()
        
        from whatsapp.services import WhatsappService
        whatsapp_service = WhatsappService()
        
        logger.info(f"📤 Envoi du PDF via WhatsApp...")
        
        receipt = whatsapp_service.send_invoice_pdf(
            recipient_number=from_number,
            customer_name=client_name,
            pdf_url=pdf_url,
            invoice_number=facture_numero
        )
        
        if receipt:
            logger.info(f"✅ PDF facture envoyé via WhatsApp - Message ID: {receipt.message_id}")
            send_facture_success(from_number, facture, produits_info, None, pdf_status="sent", pdf_url=pdf_url)
        else:
            logger.error("❌ Échec envoi PDF via WhatsApp")
            send_facture_success(from_number, facture, produits_info, None, pdf_status="failed", pdf_url=pdf_url)
        
        return {
            "success": True,
            "message_id": receipt.message_id if receipt else None,
            "pdf_url": pdf_url
        }
        
    except Exception as e:
        logger.error(f"❌ Erreur send_facture_pdf_when_ready: {e}")
        logger.exception("Traceback:")
        
        send_facture_success(
            from_number, None, produits_info, None,
            pdf_status="failed", pdf_url=None,
            facture_data={
                'numero': facture_numero,
                'client_name': client_name,
                'montant_ttc': montant_ttc,
                'date': datetime.now()
            }
        )
        
        return {"success": False, "error": str(e)}


# ========================================
# 📱 MESSAGES WHATSAPP (GÉNÉRÉS PAR GPT)
# ========================================

def send_facture_processing(from_number, facture, user):
    """🆕 Message pendant le traitement via GPT"""
    message = msg_gen.generate_facture_processing_message(
        "Facture",
        facture.client_name,
        float(facture.montant_ttc)
    )
    _send_whatsapp_message(from_number, message)


def send_facture_help(from_number, user):
    """🆕 Envoie l'aide pour créer une facture via GPT"""
    user_name = f"{user.first_name} {user.last_name}".strip() or user.email
    message = msg_gen.generate_facture_help_message(user_name)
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


def send_facture_success(from_number, facture, produits_info, user, pdf_status="sent", pdf_url=None, facture_data=None):
    """🆕 Confirmation de création réussie via GPT"""
    
    if not facture and facture_data:
        facture_dict = {
            'numero': facture_data.get('numero'),
            'client_name': facture_data.get('client_name'),
            'montant_ttc': facture_data.get('montant_ttc'),
            'date': facture_data.get('date')
        }
    else:
        facture_dict = {
            'numero': facture.numero,
            'client_name': facture.client_name,
            'montant_ttc': float(facture.montant_ttc),
            'date': facture.date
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
    
    message = msg_gen.generate_facture_success_message(
        facture_dict['numero'],
        "Facture",
        facture_dict['client_name'],
        facture_dict['montant_ttc'],
        pdf_status
    )
    
    # Ajouter warning stocks si nécessaire
    if stocks_warning:
        message += f"\n\n⚠️ Stocks limités: {stocks_warning}"
    
    _send_whatsapp_message(from_number, message)