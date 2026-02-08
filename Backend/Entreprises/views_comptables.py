"""
API pour chercher des comptables via Google Places API (New)
et gérer les mandats
"""
import base64
import json
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
import os
import requests
from datetime import datetime
from django.db import models
from django.db.models import Q
from Entreprises.models import Entreprises
from Entreprises.models.Entreprises import MandatComptable


def get_frontend_url() -> str:
    """
    Retourne l'URL du frontend selon l'environnement.
    - Si FRONTEND_URL est défini dans .env → on la prend (prod / staging)
    - Sinon → localhost:3000 (local)
    """
    return os.getenv("FRONTEND_URL", "http://localhost:3000")

PROD_BASE_URL = "https://lcaidevclariwa01.azurewebsites.net"
TEMPLATE_BUTTON_URL_PREFIX = f"{PROD_BASE_URL}/auth/login/register?prefill="

def safe_get_items_data(items, key, default=None):
    """
    Extrait des données du champ items (dict ou list)
    """
    if not items:
        return default
    
    if isinstance(items, dict):
        return items.get(key, default)
    
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict) and key in item:
                return item.get(key, default)
    
    return default

# Données démo pour développement
def get_demo_comptables(ville="Casablanca"):
    """Retourne des comptables factices pour le développement"""
    return [
        {
            "id": "demo_1",
            "google_id": "demo_1",
            "nom": "Cabinet Lahlou & Associés",
            "adresse": "123 Boulevard Mohammed V, Casablanca",
            "ville": ville,
            "telephone": "+212 5 22 54 30 30",
            "email": "contact@cabinetlahlou.com",
            "rating": 4.8,
            "reviews_count": 125,
            "photo_url": None,
        },
        {
            "id": "demo_2",
            "google_id": "demo_2",
            "nom": "Expert-Comptable Maroc SARL",
            "adresse": "456 Avenue Hassan II, Casablanca",
            "ville": ville,
            "telephone": "+212 5 22 27 76 76",
            "email": "info@expertmaroc.com",
            "rating": 4.6,
            "reviews_count": 98,
            "photo_url": None,
        },
        {
            "id": "demo_3",
            "google_id": "demo_3",
            "nom": "BDO Maroc",
            "adresse": "789 Rue Sidi Belyout, Casablanca",
            "ville": ville,
            "telephone": "+212 5 22 34 00 00",
            "email": "casablanca@bdo.ma",
            "rating": 4.7,
            "reviews_count": 150,
            "photo_url": None,
        },
    ]


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def search_comptables(request):
    """
    Cherche les comptables mieux notés dans une ville
    via Google Places API (New)
    """
    try:
        ville = request.query_params.get('ville', 'Casablanca')
        print(f"\n{'='*60}")
        print(f"🔍 SEARCH COMPTABLES - Ville: {ville}")
        
        # Récupérer la clé API
        api_key = os.getenv('GOOGLE_MAPS_API_KEY')
        if not api_key:
            # Mode développement : retourner des comptables factices
            print("⚠️ GOOGLE_MAPS_API_KEY non configurée")
            print("📋 MODE DÉMO: Retour des 3 comptables fictifs")
            demo_data = get_demo_comptables(ville)
            print(f"✅ {len(demo_data)} comptables démo retournés")
            print(f"{'='*60}\n")
            return Response({
                "success": True,
                "comptables": demo_data,
                "source": "demo"
            })
        
        print("✅ GOOGLE_MAPS_API_KEY trouvée")
        
        # Chercher les comptables via la nouvelle Places API
        search_query = f"Expert comptable à {ville}"
        print(f"🌐 Requête Google Places API (New): {search_query}")
        
        try:
            # Appel à la nouvelle Places API
            url = "https://places.googleapis.com/v1/places:searchText"
            headers = {
                "X-Goog-Api-Key": api_key,
                "Content-Type": "application/json",
                "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress,places.rating,places.userRatingCount,places.internationalPhoneNumber,places.websiteUri,places.photos"
            }
            
            payload = {
                "textQuery": search_query,
                "languageCode": "fr",
                "maxResultCount": 10,
            }
            
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            
            if response.status_code != 200:
                error_msg = response.json().get('error', {}).get('message', 'Unknown error')
                print(f"❌ Erreur Google Places API: {error_msg}")
                print("📋 Basculage en mode démo")
                return Response({
                    "success": False,
                    "error": error_msg,
                    "comptables": get_demo_comptables(ville),
                    "source": "demo_fallback"
                })
            
            data = response.json()
            comptables = []
            
            for place in data.get('places', []):
                comptable = {
                    "id": place.get('id'),
                    "google_id": place.get('id'),
                    "nom": place.get('displayName', {}).get('text', ''),
                    "adresse": place.get('formattedAddress', ''),
                    "ville": ville,
                    "telephone": place.get('internationalPhoneNumber', ''),
                    "email": place.get('websiteUri', ''),
                    "rating": place.get('rating', 0),
                    "reviews_count": place.get('userRatingCount', 0),
                    "photo_url": None,
                }
                
                # Récupérer la photo si disponible
                if place.get('photos'):
                    photo_name = place['photos'][0].get('name')
                    if photo_name:
                        comptable['photo_url'] = f"https://places.googleapis.com/v1/{photo_name}/media?key={api_key}&max_height_px=400"
                
                comptables.append(comptable)
            
            # Trier par rating
            comptables.sort(key=lambda x: x['rating'], reverse=True)
            
            print(f"✅ API Google: {len(comptables)} comptables trouvés et retournés")
            print(f"{'='*60}\n")
            
            return Response({
                "success": True,
                "comptables": comptables,
                "source": "google_places"
            })
            
        except requests.exceptions.Timeout:
            print(f"❌ Timeout - Google Places API n'a pas répondu à temps")
            print("📋 Basculage en mode démo")
            return Response({
                "success": False,
                "error": "Google Places API timeout",
                "comptables": get_demo_comptables(ville),
                "source": "demo_fallback"
            })
            
        except Exception as e:
            print(f"❌ Erreur Google Places API: {e}")
            print("📋 Basculage en mode démo")
            return Response({
                "success": False,
                "error": str(e),
                "comptables": get_demo_comptables(ville),
                "source": "demo_fallback"
            })
            
    except Exception as e:
        print(f"❌ Erreur search_comptables: {e}")
        print(f"{'='*60}\n")
        return Response(
            {"error": str(e), "comptables": []},
            status=500
        )


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def mandater_comptable(request):
    """
    Crée une demande de DEVIS (pas directement un mandat)
    Le mandat sera créé automatiquement quand le devis sera validé (signal)
    Envoie un message WhatsApp au comptable
    """
    try:
        print(f"\n{'='*60}")
        print(f"📋 DEMANDER UN DEVIS")
        print(f"Request data: {request.data}")
        
        data = request.data
        entreprise_id = data.get('entreprise_id')
        comptable_google_id = data.get('comptable_google_id')
        comptable_nom = data.get('comptable_nom')
        comptable_telephone = data.get('comptable_telephone')
        comptable_adresse = data.get('comptable_adresse')
        comptable_email = data.get('comptable_email')  # Peut être une URL ou un email
        
        print(f"Entreprise ID: {entreprise_id}")
        print(f"Comptable: {comptable_nom}")
        print(f"Téléphone: {comptable_telephone}")
        print(f"Email/Website: {comptable_email}")
        
        if not all([entreprise_id, comptable_google_id, comptable_nom, comptable_telephone]):
            print(f"❌ Paramètres manquants!")
            return Response(
                {"error": "Tous les paramètres sont requis"},
                status=400
            )
        
        # Récupérer l'entreprise
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            print(f"❌ Entreprise non trouvée: {entreprise_id}")
            return Response(
                {"error": "Entreprise non trouvée"},
                status=404
            )
        
        # 🚫 VÉRIFIER S'IL Y A DÉJÀ UN MANDAT ACCEPTÉ
        mandat_accepte = MandatComptable.objects.filter(
            entreprise=entreprise,
            statut='accepte'
        ).first()
        
        if mandat_accepte:
            print(f"⚠️ Un mandat est déjà accepté (Cabinet actif):")
            print(f"   - Comptable: {mandat_accepte.comptable_nom}")
            print(f"   - Impossible de créer une nouvelle demande")
            return Response({
                "error": "Vous avez déjà un cabinet comptable actif.",
                "active_mandate": {
                    "id": mandat_accepte.id,
                    "comptable_nom": mandat_accepte.comptable_nom,
                    "statut": "accepte",
                }
            }, status=409)
        
        # 🔥 NOUVEAU: Parser l'adresse pour extraire ville et code postal
        def parse_address(full_address: str):
            """
            Extrait ville et code postal depuis l'adresse complète
            Exemple: "Rue X, Casablanca 20200, Maroc" → ville="Casablanca", code_postal="20200"
            """
            ville = ""
            code_postal = ""
            
            if not full_address:
                return ville, code_postal
            
            # Pattern: chercher "Ville CODE_POSTAL" ou "CODE_POSTAL Ville"
            import re
            
            # Chercher un code postal (5 chiffres)
            code_postal_match = re.search(r'\b(\d{5})\b', full_address)
            if code_postal_match:
                code_postal = code_postal_match.group(1)
            
            # Chercher la ville (avant ou après le code postal)
            # Pattern: mot qui précède ou suit le code postal
            if code_postal:
                # Exemple: "Casablanca 20200" ou "20200 Casablanca"
                ville_match = re.search(rf'([A-Za-zÀ-ÿ\s-]+)\s+{code_postal}', full_address)
                if ville_match:
                    ville = ville_match.group(1).strip().rstrip(',')
                else:
                    # Essayer l'inverse: "20200 Casablanca"
                    ville_match = re.search(rf'{code_postal}\s+([A-Za-zÀ-ÿ\s-]+)', full_address)
                    if ville_match:
                        ville = ville_match.group(1).strip().split(',')[0].strip()
            
            # Si pas de code postal trouvé, chercher les villes connues
            if not ville:
                villes_maroc = ['Casablanca', 'Rabat', 'Marrakech', 'Fès', 'Tanger', 'Agadir', 'Meknès', 'Oujda', 'Kenitra', 'Tétouan', 'Safi', 'Mohammedia']
                for v in villes_maroc:
                    if v.lower() in full_address.lower():
                        ville = v
                        break
            
            print(f"📍 Parsing adresse:")
            print(f"   Adresse complète: {full_address}")
            print(f"   Ville extraite: {ville}")
            print(f"   Code postal extrait: {code_postal}")
            
            return ville, code_postal
        
        # 🔥 NOUVEAU: Détecter si comptable_email est une URL ou un vrai email
        def extract_email_from_data(email_field: str):
            """
            Détecte si le champ email est un vrai email ou une URL
            Si c'est une URL, génère un email temporaire
            """
            if not email_field:
                return None, None
            
            # Vérifier si c'est une URL (commence par http:// ou https://)
            if email_field.startswith('http://') or email_field.startswith('https://'):
                website = email_field
                # Générer un email temporaire basé sur le domaine
                import re
                domain_match = re.search(r'https?://(?:www\.)?([^/]+)', email_field)
                if domain_match:
                    domain = domain_match.group(1)
                    # Email temporaire: contact@domain.com
                    temp_email = f"contact@{domain}"
                else:
                    temp_email = None
                
                print(f"🌐 Website détecté: {website}")
                print(f"📧 Email temporaire généré: {temp_email}")
                return temp_email, website
            
            # Vérifier si c'est un email valide
            elif '@' in email_field and '.' in email_field:
                print(f"📧 Email valide détecté: {email_field}")
                return email_field, None
            
            # Cas par défaut: considérer comme invalide
            else:
                print(f"⚠️ Format email/website invalide: {email_field}")
                return None, None
        
        # 🔥 Parser l'adresse et extraire email/website
        ville, code_postal = parse_address(comptable_adresse or "")
        cabinet_email, cabinet_website = extract_email_from_data(comptable_email)
        
        # 1️⃣ Créer le Cabinet si nécessaire
        from cabinet.models import Cabinet
        cabinet = Cabinet.objects.filter(
            nom__icontains=comptable_nom[:30]
        ).first()
        
        if not cabinet:
            # 🔥 CORRECTION: Utiliser les bonnes colonnes
            cabinet = Cabinet.objects.create(
                nom=comptable_nom,
                email=cabinet_email or f"cabinet_{comptable_nom.replace(' ', '_').lower()[:20]}@claris.local",  # Email valide ou généré
                telephone=comptable_telephone,
                adresse=comptable_adresse or "",
                ville=ville or "",  # 🔥 Ville extraite
                code_postal=code_postal or "",  # 🔥 Code postal extrait
                pays="Maroc",
                actif=True,
            )
            print(f"✅ Cabinet créé: {cabinet.nom}")
            print(f"   Email: {cabinet.email}")
            print(f"   Ville: {cabinet.ville}")
            print(f"   Code postal: {cabinet.code_postal}")
        else:
            print(f"✅ Cabinet existant utilisé: {cabinet.nom}")
        
        # 3️⃣ VÉRIFIER S'IL Y A DÉJÀ UN DEVIS EN BROUILLON AVEC CE CABINET
        from core.models.models_tables import Devis
        from datetime import date
        
        # Chercher un devis en "Brouillon" pour cette entreprise ET ce cabinet
        devis_existant = Devis.objects.filter(
            entreprise_0=entreprise,
            statut="Brouillon"
        ).first()
        
        if devis_existant:
            # Vérifier si c'est du même cabinet (par le nom du comptable dans items)
            items = devis_existant.items or {}
            cabinet_info_data = safe_get_items_data(items, "cabinet_info", {})
            if isinstance(cabinet_info_data, dict):
                cabinet_existant_nom = cabinet_info_data.get("nom", "")
            
            if cabinet_existant_nom.lower() == comptable_nom.lower():
                print(f"⚠️ Un devis est déjà en brouillon pour ce cabinet: {devis_existant.numero}")
                return Response({
                    "error": "Une demande de devis est déjà en cours pour ce cabinet.",
                    "existing_devis": {
                        "numero": devis_existant.numero,
                        "date_creation": str(devis_existant.date),
                        "cabinet_nom": cabinet_existant_nom,
                    }
                }, status=409)
        
        # 4️⃣ CRÉER UN DEVIS (au lieu d'un mandat directement)
        try:
            # Générer un numéro unique pour le devis
            last_devis = Devis.objects.filter(entreprise_0=entreprise).order_by('-id').first()
            devis_number = f"DEV{date.today().year}{str(entreprise_id).zfill(4)}{(last_devis.id + 1) if last_devis else 1}"
            
            # Créer le devis avec statut Brouillon
            devis = Devis.objects.create(
                numero=devis_number,
                entreprise_0=entreprise,
                statut="Brouillon",
                client_name=comptable_nom,
                client_address=comptable_adresse or "",
                client_telephone=comptable_telephone,
                date=date.today(),
                montant_ht=0,
                montant_ttc=0,
                items={
                    "cabinet_email": cabinet_email or "",  # 🔥 Email réel
                    "cabinet_website": cabinet_website,  # 🔥 Website séparé
                    "comptable_google_id": comptable_google_id,
                    "cabinet_info": {
                        "nom": comptable_nom,
                        "email": cabinet_email or "",  # 🔥 Email réel
                        "website": cabinet_website,  # 🔥 Website séparé
                        "telephone": comptable_telephone,
                        "adresse": comptable_adresse or "",
                        "ville": ville or "",  # 🔥 Ville extraite
                        "code_postal": code_postal or "",  # 🔥 Code postal extrait
                    }
                },
            )
            print(f"✅ Devis créé: {devis.numero} (Statut: {devis.statut})")
            
            # 🔥 Générer un token d'activation unique
            import uuid
            import base64
            token_data = f"{cabinet.id}:{devis.id}:{int(datetime.now().timestamp())}"
            activation_token = base64.urlsafe_b64encode(token_data.encode()).decode()
            devis.activation_token = activation_token
            devis.save()
            print(f"🔐 Token d'activation généré et stocké: {activation_token}")
            
        except Exception as e:
            print(f"❌ Erreur création devis: {e}")
            return Response(
                {"error": f"Erreur création devis: {str(e)}"},
                status=500
            )
        
        # 5️⃣ Envoyer un message WhatsApp
        try:
            print(f"DEBUG entreprise.nom: {entreprise.nom}")
            send_whatsapp_invitation(
                phone_number=comptable_telephone,
                comptable_name=comptable_nom,
                entreprise_name=entreprise.nom,  # ← doit être le vrai nom de l’entreprise
                cabinet_id=cabinet.id,
                devis=devis  # 🔥 Passer le devis avec son token
            )
            print(f"✅ Message WhatsApp envoyé")
        except Exception as e:
            print(f"⚠️ Erreur WhatsApp: {e}")
        
        print(f"{'='*60}\n")
        
        return Response({
            "success": True,
            "message": "Demande de devis créée",
            "devis": {
                "id": devis.id,
                "numero": devis.numero,
                "statut": devis.statut,
                "date_creation": devis.date.isoformat()
            },
            "cabinet": {
                "id": cabinet.id,
                "nom": cabinet.nom,
                "email": cabinet.email,
                "ville": cabinet.ville,
                "code_postal": cabinet.code_postal,
            },
            "workflow": "Le cabinet reçoit le devis en Brouillon. Une fois validé, un mandat sera créé automatiquement."
        })
        
    except Exception as e:
        print(f"❌ Erreur mandater_comptable: {e}")
        import traceback
        traceback.print_exc()
        print(f"{'='*60}\n")
        return Response(
            {"error": str(e)},
            status=500
        )


def generate_registration_token(
    cabinet_id: int,
    devis_id: int | None,
    comptable_nom: str,
    comptable_email: str,
    comptable_telephone: str,
    comptable_adresse: str,
) -> str:
    """
    Génère le token base64 qui sera passé comme variable dynamique {{1}}
    dans le bouton du template WhatsApp.

    Le frontend décoche ce token pour pré-remplir le formulaire d'inscription.
    """
    comptable_data = {
        "cabinet_id": cabinet_id,
        "devis_id": devis_id,
        "comptable_nom": comptable_nom,
        "comptable_email": comptable_email,
        "comptable_telephone": comptable_telephone,
        "comptable_adresse": comptable_adresse,
        "timestamp": int(datetime.now().timestamp()),
    }

    token_json = json.dumps(comptable_data, ensure_ascii=False)
    registration_token = base64.urlsafe_b64encode(token_json.encode()).decode()

    print(f"🔐 Token généré : {registration_token[:60]}...")
    return registration_token


# ──────────────────────────────────────────────
# 4️⃣  ENVOI DU MESSAGE AVEC LE TEMPLATE
# ──────────────────────────────────────────────

def send_whatsapp_invitation(
    phone_number: str,
    comptable_name: str,
    entreprise_name: str,
    cabinet_id: int,
    devis=None,          # objet Devis Django (pour extraire email, adresse…)
):
    """
    Envoie le message WhatsApp via le TEMPLATE 'mandat_comptable_invitation'.

    Variables passées au template :
        Body {{1}}    →  comptable_name
        Body {{2}}    →  entreprise_name
        Button {{1}}  →  registration_token  (partie dynamique de l'URL)

    ⚡ En TEST_MODE, un message texte brut est envoyé à votre numéro
       avec le lien LOCAL pour vous permettre de tester le flow complet.
    """

    # ── 🧪 MODE TEST ──────────────────────────────
    TEST_MODE = True                          # ✅ Mettre à False en prod
    TEST_PHONE = "+212693383584"              # 📱 Votre numéro de test

    # ── Nettoyage du numéro ──
    def clean_phone(phone: str) -> str:
        if not phone:
            return ""
        cleaned = "".join(c for c in phone if c.isdigit() or c == "+")
        if cleaned and not cleaned.startswith("+"):
            cleaned = "+" + cleaned
        return cleaned

    phone_number_clean = clean_phone(TEST_PHONE if TEST_MODE else phone_number)
    test_phone_clean   = clean_phone(TEST_PHONE)
    actual_phone       = test_phone_clean if TEST_MODE else phone_number_clean

    # ── Extraction des données depuis le devis ──
    cabinet_email   = ""
    comptable_addr  = ""
    if devis and devis.items:
        cabinet_email  = devis.items.get("cabinet_email", "")
        comptable_addr = devis.items.get("cabinet_info", {}).get("adresse", "")

    # ── Génération du token ──
    registration_token = generate_registration_token(
        cabinet_id=cabinet_id,
        devis_id=devis.id if devis else None,
        comptable_nom=comptable_name,
        comptable_email=cabinet_email,
        comptable_telephone=phone_number_clean,
        comptable_adresse=comptable_addr,
    )

    # ── URLs selon l'environnement ──
    # • Bouton template  → toujours PROD  (Meta impose le domaine déclaré)
    # • Lien texte TEST  → LOCAL pour tester le flow dans votre navigateur
    prod_link  = f"{TEMPLATE_BUTTON_URL_PREFIX}{registration_token}"
    local_link = f"{get_frontend_url()}/auth/login/register?prefill={registration_token}"

    print(f"🔗 URL Prod  (bouton template) : {prod_link}")
    print(f"🔗 URL Local (test navigateur) : {local_link}")

    # ──────────────────────────────────────────
    # 🧪 TEST_MODE → message texte brut avec lien LOCAL
    # ──────────────────────────────────────────
    if TEST_MODE:
        # Définir les variables du template comme en production
        print(f"\n{'=' * 60}")
        print(f"📱 Destinataire  : {phone_number_clean}")
        print(f"   🏢 Cabinet       : {comptable_name}")
        print(f"   🏭 Entreprise    : {entreprise_name}")
        print(f"   📄 Template      : mandat_comptable_invitation")
        print(f"{'=' * 60}\n")

        template_variables = [
            comptable_name,      # Variable 1 ({{1}} dans BODY)
            entreprise_name,     # Variable 2 ({{2}} dans BODY)
            registration_token   # Variable 3 ({{1}} dans BUTTON URL)
        ]
        try:
            from whatsapp.services import WhatsappService
            whatsapp_service = WhatsappService()
            result = whatsapp_service.send_template_message(
                phone_number=actual_phone,
                template_name="consulter_le_site_web",
                template_language="en_US",
                variables=template_variables,
            )

            if result:
                print(f"✅ WhatsApp TEST envoyé à {test_phone_clean}")
                print(f"   ℹ️  Copiez le lien LOCAL dans votre navigateur pour tester")
            else:
                print(f"⚠️ WhatsApp TEST échoué à {test_phone_clean}")
            return result

        except Exception as e:
            print(f"❌ Erreur envoi WhatsApp TEST : {e}")
            import traceback
            traceback.print_exc()
            return None

    # ──────────────────────────────────────────
    # 🚀 PRODUCTION → envoi via le template Meta
    # ──────────────────────────────────────────
    print(f"\n{'=' * 60}")
    print(f"📱 MODE PRODUCTION — TEMPLATE WhatsApp")
    print(f"{'=' * 60}")
    print(f"   📞 Destinataire  : {phone_number_clean}")
    print(f"   🏢 Cabinet       : {comptable_name}")
    print(f"   🏭 Entreprise    : {entreprise_name}")
    print(f"   📄 Template      : mandat_comptable_invitation")
    print(f"{'=' * 60}\n")

    try:
        from whatsapp.services import WhatsappService
        whatsapp_service = WhatsappService()

        # ── 🔥 CORRECTION: Variables du template pour Azure ──
        # Azure Communication Services attend les variables dans un tableau simple
        # L'ordre des variables DOIT correspondre exactement à l'ordre dans le template:
        # - Body {{1}} = comptable_name
        # - Body {{2}} = entreprise_name
        # - Button {{1}} (URL dynamique) = registration_token
        
        # Note: Azure renumérote automatiquement les variables par type de composant
        # donc le Button {{1}} est bien la 3ème variable globale mais Azure
        # la traite comme {{1}} dans le contexte du bouton uniquement
        
        template_variables = [
            comptable_name,      # Variable 1 ({{1}} dans BODY)
            entreprise_name,     # Variable 2 ({{2}} dans BODY)
            registration_token   # Variable 3 ({{1}} dans BUTTON URL)
        ]
        
        print(f"📋 Variables du template (ordre Azure):")
        print(f"   [0] Body {{{{1}}}} = {comptable_name}")
        print(f"   [1] Body {{{{2}}}} = {entreprise_name}")
        print(f"   [2] Button {{{{1}}}} (URL) = {registration_token[:30]}...")

        result = whatsapp_service.send_template_message(
            phone_number=phone_number_clean,
            template_name="consulter_le_site_web",  # ✅ BON NOM
            template_language="en_US",                     # ✅ BONNE LANGUE (comme dans Azure)
            variables=template_variables,
        )
        if result:
            print(f"✅ Template WhatsApp envoyé à {phone_number_clean}")
        else:
            print(f"⚠️ Template WhatsApp échoué à {phone_number_clean}")
        return result

    except Exception as e:
        print(f"❌ Erreur envoi template WhatsApp : {e}")
        import traceback
        traceback.print_exc()
        return None


# ─────────────────────────────────────────────────────────────────
# Toutes les autres fonctions restent inchangées (get_comptable_info_view, etc.)
# ─────────────────────────────────────────────────────────────────

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_comptable_info_view(request):
    """
    Récupère les infos du comptable assigné à une entreprise
    """
    try:
        entreprise_id = request.query_params.get('entreprise_id')
        
        if not entreprise_id:
            return Response(
                {"error": "entreprise_id est requis"},
                status=400
            )
        
        # Récupérer le dossier client
        from cabinet.models import DossierClient
        dossier = DossierClient.objects.filter(entreprise_id=entreprise_id).first()
        
        if not dossier or not dossier.cabinet:
            return Response({
                "has_cabinet": False,
                "message": "Aucun comptable assigné à votre entreprise"
            })
        
        # Récupérer le cabinet
        cabinet = dossier.cabinet
        
        # Récupérer le responsable (comptable assigné)
        responsable = dossier.responsable
        
        cabinet_data = {
            "has_cabinet": True,
            "cabinet": {
                "id": cabinet.id,
                "nom": cabinet.nom,
                "email": cabinet.email,
                "telephone": cabinet.telephone,
                "adresse": cabinet.adresse,
                "ville": cabinet.ville,
                "code_postal": cabinet.code_postal,
                "pays": cabinet.pays,
                "logo": str(cabinet.logo) if cabinet.logo else None,
                "actif": cabinet.actif,
                "date_creation": cabinet.date_creation.isoformat() if cabinet.date_creation else None
            },
            "responsable": {
                "id": responsable.id if responsable else None,
                "first_name": responsable.first_name if responsable else None,
                "last_name": responsable.last_name if responsable else None,
                "email": responsable.email if responsable else None,
                "phone": responsable.phone if responsable else None,
            } if responsable else None
        }
        
        return Response(cabinet_data)
        
    except Exception as e:
        print(f"❌ Erreur get_comptable_info_view: {e}")
        return Response(
            {"error": str(e)},
            status=500
        )


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def list_mandates(request):
    """
    Liste tous les mandats existants pour une entreprise
    Utilisé pour afficher l'état des boutons (bloquer si mandat existe)
    """
    try:
        entreprise_id = request.query_params.get('entreprise_id')
        
        if not entreprise_id:
            return Response(
                {"error": "entreprise_id est requis"},
                status=400
            )
        
        # Récupérer tous les mandats pour cette entreprise (sauf ceux refusés)
        mandates = MandatComptable.objects.filter(
            entreprise_id=entreprise_id,
            statut__in=['en_attente', 'accepte']  # Ne pas compter les refusés
        ).values('id', 'comptable_google_id', 'comptable_nom', 'statut', 'date_creation')
        
        return Response({
            "mandates": list(mandates),
            "count": mandates.count()
        })
        
    except Exception as e:
        print(f"❌ Erreur list_mandates: {e}")
        return Response(
            {"error": str(e), "mandates": []},
            status=500
        )


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def list_pending_mandates(request):
    """
    Liste tous les mandats EN ATTENTE pour les cabinets
    Utilisé par l'interface Cabinet pour voir les demandes
    Retourne les mandats en cherchant par correspondance du nom
    """
    print(f"\n{'='*60}")
    print(f"🔍 list_pending_mandates APPELÉE")
    print(f"   User: {request.user}")
    print(f"   Is authenticated: {request.user.is_authenticated}")
    print(f"   Session: {request.session.session_key if hasattr(request, 'session') else 'N/A'}")
    print(f"   Headers: {dict(request.headers)}")
    print(f"{'='*60}\n")
    
    try:
        # Récupérer l'utilisateur actuel et son cabinet
        user = request.user
        
        # Vérifier que l'utilisateur est authentifié
        if not user or not user.is_authenticated:
            print(f"❌ Utilisateur non authentifié")
            return Response(
                {"error": "Vous n'êtes pas authentifié"},
                status=401
            )
        
        # 🔥 CRUCIAL: Charger le vrai Users depuis la table users avec le cabinet_id
        # request.user est un django.auth.User, on doit charger depuis notre table users
        from Utilisateurs.models import Users as UsersModel
        try:
            real_user = UsersModel.objects.get(email=user.email)
            cabinet_id = real_user.cabinet_id
        except UsersModel.DoesNotExist:
            print(f"❌ Utilisateur {user.email} non trouvé dans la table users")
            return Response(
                {"error": "Utilisateur non trouvé"},
                status=404
            )
        
        if not cabinet_id:
            print(f"❌ Utilisateur {real_user.email} (ID {real_user.id}) non rattaché à un cabinet (cabinet_id={cabinet_id})")
            return Response(
                {"error": "Vous n'êtes pas rattaché à un cabinet"},
                status=403
            )
        
        # Chercher les mandats pour ce cabinet
        from cabinet.models import Cabinet
        try:
            cabinet = Cabinet.objects.get(id=cabinet_id)
        except Cabinet.DoesNotExist:
            print(f"❌ Cabinet non trouvé: {cabinet_id}")
            return Response({"error": "Cabinet non trouvé"}, status=404)
        
        # Récupérer les mandats en attente avec correspondance du nom du Cabinet
        # Chercher en utilisant icontains() pour une correspondance flexible
        pending_mandates = MandatComptable.objects.filter(
            statut='en_attente'
        ).filter(
            Q(comptable_nom__icontains=cabinet.nom) |  # Correspondance du nom complet
            Q(comptable_nom__icontains=cabinet.nom.split()[0])  # Ou au moins le premier mot
        ).select_related('entreprise').values(
            'id', 'comptable_nom', 'entreprise__nom', 'entreprise__email',
            'date_creation'
        )
        
        print(f"✅ list_pending_mandates: Cabinet {cabinet.nom} - {pending_mandates.count()} mandats en attente")
        
        return Response({
            "cabinet": {
                "id": cabinet.id,
                "nom": cabinet.nom,
            },
            "pending_mandates": list(pending_mandates),
            "count": pending_mandates.count()
        })
        
    except Exception as e:
        print(f"❌ Erreur list_pending_mandates: {e}")
        return Response(
            {"error": str(e), "pending_mandates": []},
            status=500
        )


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def accept_mandate(request):
    """
    Accepte un mandat et rattache l'entreprise au cabinet
    Une entreprise ne peut être rattachée qu'à un seul cabinet à la fois
    """
    try:
        print(f"\n{'='*60}")
        print(f"✅ ACCEPTER MANDAT")
        print(f"Request data: {request.data}")
        
        data = request.data
        mandat_id = data.get('mandat_id')
        
        if not mandat_id:
            return Response(
                {"error": "mandat_id est requis"},
                status=400
            )
        
        # Récupérer le mandat
        try:
            mandat = MandatComptable.objects.get(id=mandat_id)
        except MandatComptable.DoesNotExist:
            return Response(
                {"error": "Mandat non trouvé"},
                status=404
            )
        
        # Vérifier que c'est le cabinet du mandat qui accepte (optionnel, voir avec ton auth)
        print(f"Mandat trouvé: {mandat.comptable_nom}")
        print(f"Entreprise: {mandat.entreprise.nom}")
        
        # 1. Mettre à jour le statut du mandat
        mandat.statut = 'accepte'
        mandat.date_reponse = datetime.now()
        mandat.save()
        print(f"✅ Statut mandat mis à jour: accepte")
        
        # 1.5. Annuler TOUS les autres mandats en_attente pour cette entreprise
        # (car un seul mandat accepté à la fois)
        autres_mandats = MandatComptable.objects.filter(
            entreprise_id=mandat.entreprise.id,
            statut='en_attente'
        ).exclude(id=mandat.id)
        
        if autres_mandats.exists():
            count = autres_mandats.count()
            autres_mandats.update(statut='annule', date_reponse=datetime.now())
            print(f"✅ {count} autre(s) mandat(s) annulé(s) pour cette entreprise")
        
        # 2. Récupérer ou créer le Cabinet correspondant au mandat
        from cabinet.models import Cabinet
        
        # Chercher un cabinet existant avec ce nom
        cabinet = Cabinet.objects.filter(nom__icontains=mandat.comptable_nom).first()
        
        if not cabinet:
            print(f"⚠️ Aucun Cabinet trouvé pour {mandat.comptable_nom}")
            return Response(
                {"error": f"Cabinet non trouvé pour {mandat.comptable_nom}"},
                status=404
            )
        
        print(f"✅ Cabinet trouvé: {cabinet.nom} (ID: {cabinet.id})")
        
        # 3. Créer ou mettre à jour le DossierClient
        from cabinet.models import DossierClient
        
        # Vérifier si cette entreprise est déjà rattachée à un autre cabinet
        ancien_dossier = DossierClient.objects.filter(
            entreprise_id=mandat.entreprise.id
        ).first()
        
        if ancien_dossier and ancien_dossier.cabinet_id != cabinet.id:
            print(f"⚠️ Entreprise était rattachée à {ancien_dossier.cabinet.nom}")
            print(f"🔄 Changement de cabinet...")
            ancien_dossier.cabinet = cabinet
            ancien_dossier.save()
        else:
            # Créer un nouveau DossierClient
            dossier, created = DossierClient.objects.get_or_create(
                entreprise_id=mandat.entreprise.id,
                defaults={
                    'cabinet': cabinet,
                }
            )
            if created:
                print(f"✅ DossierClient créé pour {mandat.entreprise.nom}")
            else:
                print(f"✅ DossierClient existant mis à jour")
                if dossier.cabinet_id != cabinet.id:
                    dossier.cabinet = cabinet
                    dossier.save()
        
        print(f"✅ Entreprise {mandat.entreprise.nom} rattachée au Cabinet {cabinet.nom}")
        print(f"{'='*60}\n")
        
        return Response({
            "success": True,
            "message": "Mandat accepté et entreprise rattachée",
            "mandat_id": mandat.id,
            "cabinet": {
                "id": cabinet.id,
                "nom": cabinet.nom,
                "email": cabinet.email,
                "telephone": cabinet.telephone,
            },
            "entreprise": {
                "id": mandat.entreprise.id,
                "nom": mandat.entreprise.nom,
            }
        })
        
    except Exception as e:
        print(f"❌ Erreur accept_mandate: {e}")
        import traceback
        traceback.print_exc()
        return Response(
            {"error": str(e)},
            status=500
        )


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def list_all_mandates(request):
    """
    Liste TOUS les mandates pour le cabinet (indépendamment du statut)
    Retourne en_attente, accepte, refuse, annule
    """
    try:
        # Récupérer le vrai Users depuis la table users
        from Utilisateurs.models import Users as UsersModel
        try:
            real_user = UsersModel.objects.get(email=request.user.email)
            cabinet_id = real_user.cabinet_id
        except UsersModel.DoesNotExist:
            return Response({"error": "Utilisateur non trouvé"}, status=404)
        
        if not cabinet_id:
            return Response(
                {"error": "Vous n'êtes pas rattaché à un cabinet"},
                status=403
            )
        
        # Récupérer le cabinet
        from cabinet.models import Cabinet
        try:
            cabinet = Cabinet.objects.get(id=cabinet_id)
        except Cabinet.DoesNotExist:
            return Response({"error": "Cabinet non trouvé"}, status=404)
        
        # Récupérer TOUS les mandates (avec correspondance du nom)
        all_mandates = MandatComptable.objects.filter(
            Q(comptable_nom__icontains=cabinet.nom) |
            Q(comptable_nom__icontains=cabinet.nom.split()[0])
        ).select_related('entreprise').values(
            'id', 'statut', 'comptable_nom', 'entreprise__nom', 
            'entreprise__email', 'date_creation', 'date_reponse'
        ).order_by('-date_creation')
        
        # Grouper par statut
        mandates_by_status = {
            'en_attente': [],
            'accepte': [],
            'refuse': [],
            'annule': []
        }
        
        for mandate in all_mandates:
            status = mandate['statut']
            if status in mandates_by_status:
                mandates_by_status[status].append(mandate)
        
        return Response({
            "cabinet": {
                "id": cabinet.id,
                "nom": cabinet.nom,
            },
            "mandates_by_status": mandates_by_status,
            "total": all_mandates.count(),
            "counts": {
                "en_attente": len(mandates_by_status['en_attente']),
                "accepte": len(mandates_by_status['accepte']),
                "refuse": len(mandates_by_status['refuse']),
                "annule": len(mandates_by_status['annule']),
            }
        })
    except Exception as e:
        print(f"❌ Erreur list_all_mandates: {e}")
        import traceback
        traceback.print_exc()
        return Response({"error": str(e)}, status=500)


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def check_active_mandate(request):
    """
    Vérifie le statut des mandats pour une entreprise:
    - Retourne le mandat ACCEPTÉ s'il en existe un (seul Cabinet actif)
    - Retourne les mandats EN ATTENTE (demandes de devis en cours)
    - Empêche la création d'une nouvelle demande si un mandat est déjà ACCEPTÉ
    
    But: Permettre au client de demander plusieurs devis (mandats en_attente)
    mais un seul mandat peut être accepté à la fois
    """
    try:
        entreprise_id = request.query_params.get('entreprise_id')
        
        if not entreprise_id:
            return Response(
                {"error": "entreprise_id est requis"},
                status=400
            )
        
        # 1. Chercher un mandat ACCEPTÉ (Cabinet actif)
        accepted_mandate = MandatComptable.objects.filter(
            entreprise_id=entreprise_id,
            statut='accepte'
        ).first()
        
        # 2. Chercher les mandats EN ATTENTE (demandes de devis)
        pending_mandates = MandatComptable.objects.filter(
            entreprise_id=entreprise_id,
            statut='en_attente'
        ).order_by('-date_creation')
        
        response_data = {
            "has_accepted_mandate": accepted_mandate is not None,
            "accepted_mandate": None,
            "pending_mandates": [],
            "message": ""
        }
        
        # Si un mandat est accepté, empêcher la création d'une nouvelle demande
        if accepted_mandate:
            response_data["accepted_mandate"] = {
                "id": accepted_mandate.id,
                "comptable_nom": accepted_mandate.comptable_nom,
                "comptable_email": accepted_mandate.comptable_email,
                "comptable_telephone": accepted_mandate.comptable_telephone,
                "statut": "accepte",
                "date_creation": accepted_mandate.date_creation.isoformat(),
                "date_reponse": accepted_mandate.date_reponse.isoformat() if accepted_mandate.date_reponse else None
            }
            response_data["message"] = "Vous avez un cabinet comptable actif. Un seul mandat accepté est autorisé à la fois."
        
        # Ajouter les mandats en attente
        if pending_mandates.exists():
            response_data["pending_mandates"] = [
                {
                    "id": m.id,
                    "comptable_nom": m.comptable_nom,
                    "comptable_email": m.comptable_email,
                    "statut": "en_attente",
                    "date_creation": m.date_creation.isoformat()
                }
                for m in pending_mandates
            ]
            if not accepted_mandate:
                response_data["message"] = f"Vous avez {pending_mandates.count()} demande(s) de devis en cours."
        
        return Response(response_data)
        
    except Exception as e:
        print(f"❌ Erreur check_active_mandate: {e}")
        return Response(
            {"error": str(e)},
            status=500
        )


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_mandate_status(request):
    """
    Récupère le statut du mandat côté entreprise (pour afficher dans "Mon comptable")
    Priorité: dernier mandat accepté > dernier mandat en_attente > dernier mandat (tout statut)
    """
    try:
        entreprise_id = request.query_params.get('entreprise_id')
        
        if not entreprise_id:
            return Response(
                {"error": "entreprise_id est requis"},
                status=400
            )
        
        # Chercher d'abord un mandat accepté (priorité haute)
        mandate = MandatComptable.objects.filter(
            entreprise_id=entreprise_id,
            statut='accepte'
        ).order_by('-date_creation').first()
        
        # Si pas d'accepté, chercher en attente
        if not mandate:
            mandate = MandatComptable.objects.filter(
                entreprise_id=entreprise_id,
                statut='en_attente'
            ).order_by('-date_creation').first()
        
        # Si toujours rien, chercher le dernier de tout statut
        if not mandate:
            mandate = MandatComptable.objects.filter(
                entreprise_id=entreprise_id
            ).order_by('-date_creation').first()
        
        if not mandate:
            return Response({
                "has_mandate": False,
                "mandate": None
            })
        
        # Retourner les infos du mandat avec le statut
        return Response({
            "has_mandate": True,
            "mandate": {
                "id": mandate.id,
                "comptable_nom": mandate.comptable_nom,
                "comptable_email": mandate.comptable_email,
                "comptable_telephone": mandate.comptable_telephone,
                "comptable_adresse": mandate.comptable_adresse,
                "statut": mandate.statut,
                "date_creation": mandate.date_creation.isoformat(),
                "date_reponse": mandate.date_reponse.isoformat() if mandate.date_reponse else None,
                "status_label": {
                    "en_attente": "En attente de réponse",
                    "accepte": "✅ Accepté",
                    "refuse": "❌ Refusé",
                    "annule": "Annulé"
                }.get(mandate.statut, mandate.statut)
            }
        })
        
    except Exception as e:
        print(f"❌ Erreur get_mandate_status: {e}")
        import traceback
        traceback.print_exc()
        return Response(
            {"error": str(e)},
            status=500
        )


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def cancel_mandate(request):
    """
    Annule une demande de mandat qui n'a pas encore été approuvée
    Une fois approuvée, elle ne peut pas être annulée via cette endpoint
    """
    try:
        print(f"\n{'='*60}")
        print(f"🚫 ANNULER MANDAT")
        print(f"Request data: {request.data}")
        
        data = request.data
        mandat_id = data.get('mandat_id')
        
        if not mandat_id:
            return Response(
                {"error": "mandat_id est requis"},
                status=400
            )
        
        # Récupérer le mandat
        try:
            mandat = MandatComptable.objects.get(id=mandat_id)
        except MandatComptable.DoesNotExist:
            return Response(
                {"error": "Mandat non trouvé"},
                status=404
            )
        
        # Vérifier que le mandat est annulable (pas approuvé)
        if mandat.statut == 'accepte':
            print(f"❌ Impossible d'annuler un mandat approuvé")
            return Response({
                "error": "Impossible d'annuler un mandat qui a été approuvé",
                "current_status": mandat.statut
            }, status=403)  # 403 = Forbidden
        
        # Mettre à jour le statut à 'annule'
        mandat.statut = 'annule'
        mandat.save()
        
        print(f"✅ Mandat annulé: {mandat.comptable_nom}")
        print(f"   Entreprise: {mandat.entreprise.nom}")
        print(f"{'='*60}\n")
        
        return Response({
            "success": True,
            "message": "Demande de mandat annulée avec succès",
            "mandat_id": mandat.id,
            "comptable_nom": mandat.comptable_nom,
            "new_status": mandat.statut
        })
        
    except Exception as e:
        print(f"❌ Erreur cancel_mandate: {e}")
        import traceback
        traceback.print_exc()
        return Response(
            {"error": str(e)},
            status=500
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@authentication_classes([SessionAuthentication])
def cabinet_cancel_mandate(request):
    """
    Le cabinet annule son mandat accepté
    Endpoint: POST /api/cabinet/mandates/{mandat_id}/annuler/
    Permet de libérer l'entreprise pour tester avec d'autres cabinets
    """
    try:
        print(f"\n{'='*60}")
        print(f"🚫 CABINET ANNULE LE MANDAT")
        print(f"Request data: {request.data}")
        
        data = request.data
        mandat_id = data.get('mandat_id')
        
        if not mandat_id:
            return Response(
                {"error": "mandat_id est requis"},
                status=400
            )
        
        # Récupérer le mandat
        try:
            mandat = MandatComptable.objects.get(id=mandat_id)
        except MandatComptable.DoesNotExist:
            return Response(
                {"error": "Mandat non trouvé"},
                status=404
            )
        
        # Vérifier que le cabinet peut l'annuler
        if mandat.statut not in ['accepte', 'en_attente']:
            return Response({
                "error": f"Le mandat ne peut être annulé (statut actuel: {mandat.statut})",
                "current_status": mandat.statut
            }, status=400)
        
        # Mettre à jour le statut à 'annule'
        ancien_statut = mandat.statut
        mandat.statut = 'annule'
        mandat.save()
        
        # Détacher l'entreprise du cabinet
        entreprise = mandat.entreprise
        if entreprise and entreprise.cabinet_id is not None:
            ancien_cabinet = entreprise.cabinet.nom if entreprise.cabinet else "Inconnu"
            entreprise.cabinet = None
            entreprise.save()
            print(f"🔗 Entreprise détachée du cabinet:")
            print(f"   - Entreprise: {entreprise.nom}")
            print(f"   - Cabinet avant: {ancien_cabinet}")
            print(f"   - Cabinet après: Détaché (NULL)")
        
        print(f"✅ Mandat annulé par le cabinet:")
        print(f"   - Comptable: {mandat.comptable_nom}")
        print(f"   - Entreprise: {mandat.entreprise.nom}")
        print(f"   - Ancien statut: {ancien_statut}")
        print(f"   - Nouveau statut: annulé")
        print(f"{'='*60}\n")
        
        return Response({
            "success": True,
            "message": "Mandat annulé avec succès. L'entreprise est maintenant libre de demander un nouveau devis.",
            "mandat_id": mandat.id,
            "comptable_nom": mandat.comptable_nom,
            "new_status": mandat.statut
        })
        
    except Exception as e:
        print(f"❌ Erreur cabinet_cancel_mandate: {e}")
        import traceback
        traceback.print_exc()
        return Response(
            {"error": str(e)},
            status=500
        )