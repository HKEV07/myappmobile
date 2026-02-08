# Facturations/Factures/tasks.py
from celery import shared_task
from django.core.cache import cache
from io import BytesIO
import traceback
import time
import base64
import json
import inspect

from utils.azure_storage import storage_file
from Facturations.Factures.services.generate_facture_sas_token import generate_facture_sas_token
from Facturations.Factures.services.email_facture_service import send_facture_email_with_pdf
from core.models.models_tables import FacturationFacture, Clients
from Utilisateurs.models import Users
from Entreprises.models import Entreprises

# ⭐ DEBUG : Vérifier quelle fonction est importée
print("=" * 80)
print("🔍 DEBUG IMPORT - FACTURES TASKS")
print("=" * 80)

try:
    from Facturations.Devis.services.pdf_generator_service import generate_Facture_pdf
    print(f"✅ Import de generate_Facture_pdf réussi")
    print(f"📍 Fichier : {generate_Facture_pdf.__code__.co_filename}")
    print(f"📝 Ligne : {generate_Facture_pdf.__code__.co_firstlineno}")
    
    # Vérifier le code source
    source = inspect.getsource(generate_Facture_pdf)
    if "generate_pdf_document" in source:
        print("✅ Cette fonction appelle generate_pdf_document")
    else:
        print("❌ ATTENTION : Cette fonction N'appelle PAS generate_pdf_document !")
        print("⚠️  Vous utilisez probablement une VIEILLE VERSION")
        print("\n📄 Code actuel de la fonction :")
        print(source[:500])  # Premiers 500 caractères
        
except Exception as e:
    print(f"❌ Erreur lors de l'import : {e}")
    traceback.print_exc()

print("=" * 80)


@shared_task(bind=True, name='Facturations.Factures.tasks.generate_facture_pdf_task')
def generate_facture_pdf_task(self, facture_id, user_id, entreprise_id):
    """
    Tâche Celery pour générer le PDF de la facture de manière asynchrone
    """
    try:
        print("=" * 80)
        print(f"🚀 GÉNÉRATION PDF FACTURE - ID: {facture_id}")
        print("=" * 80)
        print(f"👤 User ID: {user_id}")
        print(f"🏢 Entreprise ID: {entreprise_id}")
        
        # Récupérer la facture
        facture = FacturationFacture.objects.get(id=facture_id, entreprise_0_id=entreprise_id)
        user = Users.objects.get(id=user_id)
        entreprise = Entreprises.objects.get(id=entreprise_id)
        
        print(f"✅ Facture récupérée : {facture.numero}")
        print(f"✅ User récupéré : {user.email}")
        print(f"✅ Entreprise récupérée : {entreprise.nom}")
        
        # Récupérer le nom complet de l'utilisateur
        user_denomination = getattr(user, 'denomination', None) or \
                           f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip() or \
                           getattr(user, 'username', '') or \
                           user.email
        
        print(f"👤 User denomination: {user_denomination}")
        
        # Préparer les données pour le PDF
        facture_data_pdf = {
            'numero': getattr(facture, 'numero', ''),
            'date': str(getattr(facture, 'date', '')),
            'intitule': getattr(facture, 'intitule', '') or '',
            'type': getattr(facture, 'type', 'Facture') or 'Facture',
            'reglement': getattr(facture, 'reglement', '30 jours') or '30 jours',
            'remise': float(getattr(facture, 'remise', 0) or 0),
            'sous_total_ht': float(getattr(facture, 'sous_total_ht', 0) or 0),
            'remise_global': float(getattr(facture, 'remise_global', 0) or 0),
            'montant_ht': float(getattr(facture, 'montant_ht', 0)),
            'montant_ttc': float(getattr(facture, 'montant_ttc', 0)),
            'logo': getattr(facture, 'logo', None),
            'theme': getattr(facture, 'theme', None) or 'standard',
            'primaryColor': getattr(facture, 'primary_color', None) or '#3b82f6',
            'showTVA': getattr(facture, 'show_tva', True) if getattr(facture, 'show_tva', True) is not None else True,
            'showIntitule': getattr(facture, 'show_intitule', True) if getattr(facture, 'show_intitule', True) is not None else True,
            'showDueDate': getattr(facture, 'show_due_date', True) if getattr(facture, 'show_due_date', True) is not None else True,
            'showEchance': getattr(facture, 'show_echance', True) if getattr(facture, 'show_echance', True) is not None else True,
            'currency': getattr(facture, 'devise', 'MAD') or 'MAD',
            'showWatermark': True,
            'watermarkOpacity': 0.05,
            'watermarkSize': 40,
            'watermarkGrayscale': False,
            'client': {
                'name': getattr(facture, 'client_name', ''),
                'address': getattr(facture, 'client_address', '') or '',
                'complement': getattr(facture, 'client_complement', '') or '',
                'postalCode': getattr(facture, 'client_postalcode', '') or '',
                'city': getattr(facture, 'client_city', '') or '',
                'country': getattr(facture, 'client_country', 'Maroc') or 'Maroc',
                'ice': getattr(facture, 'client_ice', '') or '',
                'telephone': getattr(facture, 'client_telephone', '') or ''
            },
            'entreprise': {
                "name": entreprise.nom,
                "nom": entreprise.nom,
                "address": entreprise.adresse,
                "adresse": entreprise.adresse,
                "city": getattr(entreprise, 'ville', '') or '',
                "postal_code": getattr(entreprise, 'code_postal', '') or '',
                "country": getattr(entreprise, 'pays', '') or '',
                "email": getattr(entreprise, 'email', '') or '',
                "phone": getattr(entreprise, 'telephone', '') or '',
                "telephone": getattr(entreprise, 'telephone', '') or '',
                "rib": entreprise.rib,
                "ice": entreprise.ice,
                "siret": entreprise.ice,
                "rc": entreprise.rc,
                "tp": entreprise.tp,
                "code_swift": entreprise.code_swift,
                "tva_intracom": entreprise.id_fiscale,
                "id_fiscale": entreprise.id_fiscale,
                "workspace": getattr(entreprise, 'site_web', '') or '',
            },
            'items': (facture.items if isinstance(facture.items, list) else json.loads(facture.items or "[]")),
            'user_email': user.email,
            'user_denomination': user_denomination.strip(),
        }
        
        print(f"📊 Données PDF préparées:")
        print(f"   - Numéro: {facture_data_pdf['numero']}")
        print(f"   - Thème: {facture_data_pdf['theme']}")
        print(f"   - Couleur: {facture_data_pdf['primaryColor']}")
        print(f"   - Devise: {facture_data_pdf['currency']}")
        print(f"   - Items: {len(facture_data_pdf['items'])}")
        
        # ⭐⭐⭐ APPEL DE LA FONCTION - AVEC DEBUG
        print("=" * 80)
        print("📄 APPEL À generate_Facture_pdf()")
        print(f"📍 Fichier de la fonction: {generate_Facture_pdf.__code__.co_filename}")
        print("=" * 80)
        
        pdf_bytes = generate_Facture_pdf(facture_data_pdf)
        
        print("=" * 80)
        print(f"✅ PDF généré - Taille: {len(pdf_bytes)} bytes")
        print("=" * 80)
        
        # Nom de fichier sans caractères spéciaux
        safe_numero = facture_data_pdf['numero'].replace('/', '_').replace('\\', '_')
        pdf_filename = f"Facture_{safe_numero}.pdf"
        
        print(f"📝 Nom du fichier: {pdf_filename}")
        
        # Créer un objet file-like pour Azure
        pdf_file = BytesIO(pdf_bytes)
        pdf_file.name = pdf_filename
        
        # Upload vers Azure
        print(f"☁️ Upload vers Azure...")
        operation = "ventes"
        
        id_doc = storage_file(
            pdf_filename,
            pdf_file,
            operation,
            user_denomination.strip(),
            user_id
        )
        
        if not id_doc or isinstance(id_doc, tuple):
            raise Exception("Échec de l'upload Azure")
        
        print(f"✅ Upload réussi - ID doc: {id_doc}")
        
        # Construire le blob_path
        blob_path = f"{user_denomination.strip()}/{operation}/{pdf_filename}"
        print(f"📍 Blob path: {blob_path}")
        
        # Mettre à jour la facture
        facture.id_doc = id_doc
        facture.pdf_url = blob_path
        facture.save()
        
        print(f"💾 Facture mise à jour dans la base")
        
        # Attendre et générer SAS token
        print(f"⏳ Génération du SAS token...")
        max_retries = 10
        retry_delay = 1
        sas_url = None
        
        for attempt in range(max_retries):
            sas_url = generate_facture_sas_token(blob_path, facture.numero)
            
            if sas_url:
                print(f"✅ SAS token généré après {attempt + 1} tentative(s)")
                break
            
            if attempt < max_retries - 1:
                print(f"⏳ Tentative {attempt + 1}/{max_retries} - Attente {retry_delay}s...")
                time.sleep(retry_delay)
        
        if not sas_url:
            raise Exception(f"Blob non disponible après {max_retries} tentatives")
        
        # Stocker dans le cache
        cache_key = f"facture_pdf_{facture_id}"
        cache.set(cache_key, sas_url, 86400)
        
        print("=" * 80)
        print(f"✅✅✅ SUCCÈS COMPLET - Facture {facture_id}")
        print(f"🔗 URL: {sas_url[:100]}...")
        print("=" * 80)
        
        return {
            'success': True,
            'pdf_url': sas_url,
            'facture_id': facture_id,
            'id_doc': id_doc,
            'blob_path': blob_path,
            'task_id': self.request.id,
            'currency': facture_data_pdf['currency']
        }
        
    except FacturationFacture.DoesNotExist:
        error_msg = f"Facture {facture_id} introuvable"
        print(f"❌ {error_msg}")
        return {'success': False, 'error': error_msg}
        
    except Exception as e:
        error_msg = f"Erreur génération PDF: {str(e)}"
        print("=" * 80)
        print(f"❌❌❌ ERREUR")
        print(f"Message: {error_msg}")
        print("=" * 80)
        traceback.print_exc()
        print("=" * 80)
        return {'success': False, 'error': error_msg}


@shared_task(bind=True, name='Facturations.Factures.tasks.send_facture_email_task')
def send_facture_email_task(self, facture_id, entreprise_id):
    """
    Tâche Celery pour envoyer une facture par email de manière asynchrone
    """
    cache_key = f"facture_email_status_{facture_id}"
    
    try:
        print(f"📧 Démarrage envoi email pour facture {facture_id}")
        
        # ⭐ METTRE À JOUR LE CACHE - TRAITEMENT
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': 'Génération du PDF en cours...',
            'task_id': self.request.id
        }, 600)
        
        # Récupérer la facture
        try:
            facture = FacturationFacture.objects.get(id=facture_id, entreprise_0_id=entreprise_id)
        except FacturationFacture.DoesNotExist:
            raise Exception(f"Facture {facture_id} introuvable")
        
        # Parser les items JSON
        items = facture.items if isinstance(facture.items, list) else json.loads(facture.items or "[]")
        
        # Récupérer l'entreprise
        from Facturations.Factures.services.get_entreprise_complete import get_entreprise_complete
        entreprise_data = {}
        if facture.entreprise:
            entreprise_data = facture.entreprise
        elif facture.entreprise_0:
            entreprise_data = get_entreprise_complete(facture.entreprise_0.id)
        
        # ⭐ METTRE À JOUR LE CACHE - GÉNÉRATION PDF
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': 'Génération du PDF de la facture...',
            'task_id': self.request.id
        }, 600)
        
        # Construire payload pour PDF
        facture_data = {
            "numero": facture.numero,
            "date": str(facture.date),
            "intitule": facture.intitule or "",
            "type": facture.type or "Facture",
            "reglement": facture.reglement or "30 jours",
            "remise": float(facture.remise or 0),
            "sous_total_ht": float(facture.sous_total_ht or 0),
            "remise_global": float(facture.remise_global or 0),
            "montant_ht": float(facture.montant_ht or 0),
            "montant_ttc": float(facture.montant_ttc or 0),
            "logo": facture.logo,
            "theme": getattr(facture, 'theme', None) or "standard",
            "primaryColor": getattr(facture, 'primary_color', None) or "#3b82f6",
            "showTVA": getattr(facture, 'show_tva', True) if getattr(facture, 'show_tva', True) is not None else True,
            "showIntitule": getattr(facture, 'show_intitule', True) if getattr(facture, 'show_intitule', True) is not None else True,
            "showDueDate": getattr(facture, 'show_due_date', True) if getattr(facture, 'show_due_date', True) is not None else True,
            "showEchance": getattr(facture, 'show_echance', True) if getattr(facture, 'show_echance', True) is not None else True,
            "currency": getattr(facture, 'devise', None) or "MAD",
            "client": {
                "name": facture.client_name,
                "address": facture.client_address,
                "complement": facture.client_complement,
                "postalCode": facture.client_postalcode,
                "city": facture.client_city,
                "country": facture.client_country,
                "ice": facture.client_ice,
                "telephone": facture.client_telephone,
            },
            "items": items,
            "entreprise": entreprise_data
        }
        
        # Générer le PDF
        from Facturations.Devis.services.pdf_generator_service import generate_Facture_pdf
        pdf_bytes = generate_Facture_pdf(facture_data)
        pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")
        
        print(f"✅ PDF généré - Taille: {len(pdf_bytes)} bytes")
        
        # ⭐ METTRE À JOUR LE CACHE - RECHERCHE EMAIL
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': 'Recherche de l\'email du client...',
            'task_id': self.request.id
        }, 600)
        
        # Récupérer l'email du client
        from django.db.models import Q
        client = Clients.objects.filter(
            entreprise_id=entreprise_id
        ).filter(
            Q(societe=facture.client_name) | Q(nom=facture.client_name)
        ).first()
        
        if not client or not client.email:
            raise Exception("Email du client non trouvé")
        
        print(f"📧 Email destinataire: {client.email}")
        
        # ⭐ METTRE À JOUR LE CACHE - ENVOI EMAIL
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': f'Envoi de l\'email à {client.email}...',
            'task_id': self.request.id,
            'client_email': client.email
        }, 600)
        
        # Envoyer l'email
        result = send_facture_email_with_pdf(
            to_email=client.email,
            client_name=client.nom or facture.client_name,
            facture_data={
                "numero": facture_data["numero"],
                "date": facture_data["date"],
                "montant_ttc": facture_data["montant_ttc"],
                "entreprise": facture_data["entreprise"],
                "currency": facture_data.get("currency", "MAD")
            },
            pdf_content=pdf_base64,
            pdf_filename=f"Facture_{facture_data['numero']}.pdf"
        )
        
        print(f"✅ Email envoyé avec succès - Result: {result}")
        
        # Mettre à jour le statut à "Envoyée"
        from django.utils import timezone
        facture.statut = "Envoyée"
        facture.date_modification = timezone.now()
        facture.save(update_fields=["statut", "date_modification"])
        
        print(f"💾 Statut facture mis à jour: Envoyée")
        
        # ⭐ METTRE À JOUR LE CACHE - SUCCÈS
        cache.set(cache_key, {
            'status': 'SUCCESS',
            'message': f'Email envoyé avec succès à {client.email}',
            'task_id': self.request.id,
            'client_email': client.email
        }, 600)
        
        return {
            'success': True,
            'message': f'Email envoyé avec succès à {client.email}',
            'client_email': client.email,
            'facture_numero': facture.numero
        }
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Erreur lors de l'envoi de l'email: {error_msg}")
        traceback.print_exc()
        
        # ⭐ METTRE À JOUR LE CACHE - ERREUR
        cache.set(cache_key, {
            'status': 'FAILURE',
            'error': error_msg,
            'task_id': self.request.id
        }, 600)
        
        return {
            'success': False,
            'error': error_msg
        }
