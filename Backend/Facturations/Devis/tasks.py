# Facturations/Devis/tasks.py
from celery import shared_task
from django.core.cache import cache
from django.utils import timezone
from io import BytesIO
import traceback
import json
import base64

from utils.azure_storage import storage_file
from Facturations.Devis.services.pdf_generator_service import generate_devis_pdf
from Facturations.Devis.services.generate_devis_sas_token import generate_devis_sas_token
from Facturations.Devis.services.send_devis_email_with_pdf import send_devis_email_with_pdf
from core.models.models_tables import Devis, Clients
from Utilisateurs.models import Users
from Entreprises.models import Entreprises


@shared_task(bind=True, name='Facturations.Devis.tasks.generate_devis_pdf_task')
def generate_devis_pdf_task(self, devis_id, user_id, entreprise_id):
    """
    Tâche Celery pour générer le PDF du devis de manière asynchrone
    """
    try:
        print(f"🚀 Démarrage génération PDF pour devis {devis_id}")
        print(f"👤 User ID: {user_id}, Entreprise ID: {entreprise_id}")
        
        # Récupérer le devis
        devis = Devis.objects.get(id=devis_id, entreprise_0_id=entreprise_id)
        user = Users.objects.get(id=user_id)
        entreprise = Entreprises.objects.get(id=entreprise_id)
        
        # ✅ Récupérer le nom complet de l'utilisateur
        user_denomination = getattr(user, 'denomination', None) or \
                           f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip() or \
                           getattr(user, 'username', '') or \
                           user.email
        
        # Utiliser getattr() pour tous les champs pour éviter AttributeError
        devis_data_pdf = {
            'numero': getattr(devis, 'numero', ''),
            'date': str(getattr(devis, 'date', '')),
            'intitule': getattr(devis, 'intitule', '') or '',
            'type': getattr(devis, 'type', 'devis') or 'devis',
            'reglement': getattr(devis, 'reglement', '30 jours') or '30 jours',
            'remise': float(getattr(devis, 'remise', 0) or 0),
            'sous_total_ht': float(getattr(devis, 'sous_total_ht', 0) or 0),
            'remise_global': float(getattr(devis, 'remise_global', 0) or 0),
            'montant_ht': float(getattr(devis, 'montant_ht', 0)),
            'montant_ttc': float(getattr(devis, 'montant_ttc', 0)),
            'logo': getattr(devis, 'logo', None),
            'theme': getattr(devis, 'theme', None) or 'standard',
            'primaryColor': getattr(devis, 'primary_color', None) or '#3b82f6',
            'showTVA': getattr(devis, 'show_tva', True) if getattr(devis, 'show_tva', True) is not None else True,
            'showIntitule': getattr(devis, 'show_intitule', True) if getattr(devis, 'show_intitule', True) is not None else True,
            'showDueDate': getattr(devis, 'show_due_date', True) if getattr(devis, 'show_due_date', True) is not None else True,
            'showEchance': getattr(devis, 'show_echance', True) if getattr(devis, 'show_echance', True) is not None else True,
            'currency': getattr(devis, 'devise', 'MAD') or 'MAD',
            'showWatermark': True,
            'watermarkOpacity': 0.05,
            'watermarkSize': 40,
            'watermarkGrayscale': False,
            'client': {
                'name': getattr(devis, 'client_name', ''),
                'address': getattr(devis, 'client_address', '') or '',
                'complement': getattr(devis, 'client_complement', '') or '',
                'postalCode': getattr(devis, 'client_postalcode', '') or '',
                'city': getattr(devis, 'client_city', '') or '',
                'country': getattr(devis, 'client_country', 'Maroc') or 'Maroc',
                'ice': getattr(devis, 'client_ice', '') or '',
                'telephone': getattr(devis, 'client_telephone', '') or ''
            },
            'entreprise': {
                # Alias multiples pour que FooterCanvas les trouve peu importe la clé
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
                "siret": entreprise.ice,           # alias utilisé par draw_footer
                "rc": entreprise.rc,
                "tp": entreprise.tp,
                "code_swift": entreprise.code_swift,
                "tva_intracom": entreprise.id_fiscale,
                "id_fiscale": entreprise.id_fiscale,
                "workspace": getattr(entreprise, 'site_web', '') or '',
            },
            'items': getattr(devis, 'items', []),
            'user_email': user.email,
            'user_denomination': user_denomination.strip(),
        }
        
        print(f"💰 Devise utilisée: {devis_data_pdf['currency']}")
        print(f"📊 Données PDF préparées pour devis {devis_id}")
        
        # Générer le PDF
        print(f"📄 Génération du PDF...")
        pdf_bytes = generate_devis_pdf(devis_data_pdf)
        
        # ⭐ CORRECTION : Nom de fichier sans caractères spéciaux
        safe_numero = devis_data_pdf['numero'].replace('/', '_').replace('\\', '_')
        pdf_filename = f"Devis_{safe_numero}.pdf"
        
        # Créer un objet file-like pour Azure
        pdf_file = BytesIO(pdf_bytes)
        pdf_file.name = pdf_filename
        
        # Upload vers Azure
        print(f"☁️ Upload vers Azure: {pdf_filename}")
        operation = "devis"
        
        # ⭐ storage_file retourne l'ID du document
        id_doc = storage_file(
            pdf_filename,
            pdf_file,
            operation,
            user_denomination.strip(),
            user_id
        )
        
        if not id_doc or isinstance(id_doc, tuple):
            raise Exception("Échec de l'upload Azure")
        
        # ⭐⭐ CORRECTION CRITIQUE : 
        # storage_file utilise user_denomination (le nom) dans le chemin
        # Nous devons construire le blob_path EXACTEMENT comme storage_file le fait
        blob_path = f"{user_denomination.strip()}/{operation}/{pdf_filename}"
        
        print(f"📍 Blob path construit (avec nom utilisateur): {blob_path}")
        
        # Mettre à jour le devis avec l'ID du document et le chemin
        devis.id_doc = id_doc
        devis.pdf_url = blob_path
        devis.save()
        
        print(f"💾 Devis mis à jour - id_doc: {id_doc}, pdf_url: {blob_path}")
        
        # Générer le SAS token
        print(f"🔐 Génération du SAS token pour: {blob_path}")
        sas_url = generate_devis_sas_token(blob_path)
        
        if not sas_url:
            print(f"❌ Échec SAS token pour le chemin: '{blob_path}'")
            print(f"🔍 Vérifier que storage_file a bien uploadé à: '{blob_path}'")
            raise Exception("Échec de la génération du SAS token")
        
        # Stocker l'URL dans le cache (24 heures)
        cache_key = f"devis_pdf_{devis_id}"
        cache.set(cache_key, sas_url, 86400)
        
        print(f"✅ PDF généré avec succès pour devis {devis_id}")
        print(f"🔗 URL SAS générée et mise en cache")
        
        return {
            'success': True,
            'pdf_url': sas_url,
            'devis_id': devis_id,
            'id_doc': id_doc,
            'blob_path': blob_path,
            'task_id': self.request.id,
            'currency': devis_data_pdf['currency']
        }
        
    except Devis.DoesNotExist:
        error_msg = f"Devis {devis_id} introuvable"
        print(f"❌ {error_msg}")
        return {'success': False, 'error': error_msg}
        
    except Exception as e:
        error_msg = f"Erreur génération PDF: {str(e)}"
        print(f"❌ {error_msg}")
        traceback.print_exc()
        return {'success': False, 'error': error_msg}


@shared_task(bind=True, name='Facturations.Devis.tasks.send_devis_email_task')
def send_devis_email_task(self, devis_id, entreprise_id):
    """
    Tâche Celery pour envoyer le devis par email de manière asynchrone
    """
    print("=" * 80)
    print(f"🚀 TÂCHE CELERY DÉMARRÉE - Task ID: {self.request.id}")
    print(f"📧 Devis ID: {devis_id}, Entreprise ID: {entreprise_id}")
    print("=" * 80)
    
    try:
        print(f"📧 Démarrage envoi email pour devis {devis_id}")
        
        # Stocker le statut dans le cache
        cache_key = f"devis_email_status_{devis_id}"
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': 'Préparation de l\'email...',
            'task_id': self.request.id
        }, 600)  # 10 minutes
        
        # 1) Récupération du devis et entreprise
        devis = Devis.objects.filter(id=devis_id, entreprise_0_id=entreprise_id).first()
        
        if not devis:
            error_msg = "Devis non trouvé"
            cache.set(cache_key, {
                'status': 'FAILURE',
                'error': error_msg,
                'task_id': self.request.id
            }, 600)
            return {'success': False, 'error': error_msg}
        
        entreprise = devis.entreprise_0
        if not entreprise:
            error_msg = "Entreprise non trouvée"
            cache.set(cache_key, {
                'status': 'FAILURE',
                'error': error_msg,
                'task_id': self.request.id
            }, 600)
            return {'success': False, 'error': error_msg}
        
        # 2) Récupération du client
        client = (
            Clients.objects
            .filter(entreprise_id=entreprise_id)
            .filter(societe__iexact=devis.client_name)
            .first()
        )
        
        if not client:
            client = (
                Clients.objects
                .filter(entreprise_id=entreprise_id)
                .filter(societe__icontains=devis.client_name)
                .first()
            )
        
        if not client:
            client = (
                Clients.objects
                .filter(entreprise_id=entreprise_id)
                .filter(nom__icontains=devis.client_name)
                .first()
            )
        
        if not client:
            error_msg = f"Client '{devis.client_name}' non trouvé"
            cache.set(cache_key, {
                'status': 'FAILURE',
                'error': error_msg,
                'task_id': self.request.id
            }, 600)
            return {'success': False, 'error': error_msg}
        
        if not client.email:
            error_msg = f"L'email du client '{client.nom}' n'est pas renseigné"
            cache.set(cache_key, {
                'status': 'FAILURE',
                'error': error_msg,
                'task_id': self.request.id
            }, 600)
            return {'success': False, 'error': error_msg}
        
        # 3) Préparer le PDF
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': 'Génération du PDF...',
            'task_id': self.request.id
        }, 600)
        
        items_data = devis.items
        if isinstance(items_data, str):
            items_list = json.loads(items_data)
        else:
            items_list = items_data or []
        
        devis_complet = {
            "numero": devis.numero,
            "date": devis.date,
            "montant_ht": float(devis.montant_ht or 0),
            "montant_ttc": float(devis.montant_ttc or 0),
            "intitule": devis.intitule or "",
            "type": devis.type or "devis",
            "reglement": devis.reglement or "30 jours",
            "remise": float(devis.remise or 0),
            "sous_total_ht": float(devis.sous_total_ht or 0),
            "remise_global": float(devis.remise_global or 0),
            "logo": devis.logo,
            "theme": getattr(devis, 'theme', None) or 'standard',
            "primaryColor": getattr(devis, 'primary_color', None) or '#3b82f6',
            "showTVA": getattr(devis, 'show_tva', True) if getattr(devis, 'show_tva', True) is not None else True,
            "showIntitule": getattr(devis, 'show_intitule', True) if getattr(devis, 'show_intitule', True) is not None else True,
            "showDueDate": getattr(devis, 'show_due_date', True) if getattr(devis, 'show_due_date', True) is not None else True,
            "showEchance": getattr(devis, 'show_echance', True) if getattr(devis, 'show_echance', True) is not None else True,
            "currency": getattr(devis, 'devise', None) or 'MAD',
            "items": items_list,
            "client": {
                "name": devis.client_name,
                "address": devis.client_address,
                "complement": devis.client_complement,
                "postalCode": devis.client_postalcode,
                "city": devis.client_city,
                "country": devis.client_country,
                "ice": devis.client_ice,
                "telephone": devis.client_telephone,
            },
            "entreprise": {
                "nom": entreprise.nom,
                "email": entreprise.email,
                "telephone": entreprise.telephone,
                "adresse": entreprise.adresse,
                "rib": entreprise.rib,
                "code_swift": entreprise.code_swift,
                "ice": entreprise.ice,
                "rc": entreprise.rc,
                "tp": entreprise.tp,
                "id_fiscale": entreprise.id_fiscale
            }
        }
        
        pdf_bytes = generate_devis_pdf(devis_complet)
        pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")
        pdf_filename = f"Devis_{devis.numero}.pdf"
        
        # 4) Envoyer l'email
        cache.set(cache_key, {
            'status': 'STARTED',
            'message': f'Envoi de l\'email à {client.email}...',
            'task_id': self.request.id
        }, 600)
        
        print(f"📧 Envoi email à: {client.email}")
        
        send_devis_email_with_pdf(
            to_email=client.email,
            client_name=client.nom or client.societe,
            devis_data={
                "numero": devis.numero,
                "date": devis.date,
                "montant_ttc": float(devis.montant_ttc or 0),
                "entreprise_nom": entreprise.nom,
                "entreprise_email": entreprise.email,
                "entreprise_telephone": entreprise.telephone,
                "entreprise_adresse": entreprise.adresse
            },
            pdf_content=pdf_base64,
            pdf_filename=pdf_filename
        )
        
        # 5) Mettre à jour statut devis
        devis.statut = "Envoyé"
        devis.date_modification = timezone.now()
        devis.save()
        
        # Marquer comme complété
        cache.set(cache_key, {
            'status': 'SUCCESS',
            'message': f'Email envoyé avec succès à {client.email}',
            'client_email': client.email,
            'task_id': self.request.id
        }, 600)
        
        print(f"✅ Email envoyé avec succès pour devis {devis_id}")
        print(f"💾 Cache mis à jour avec status SUCCESS")
        
        return {
            'success': True,
            'message': f'Devis envoyé avec succès à {client.email}',
            'client_email': client.email,
            'devis_id': devis_id,
            'task_id': self.request.id
        }
        
    except Exception as e:
        error_msg = f"Erreur lors de l'envoi email: {str(e)}"
        print(f"❌ {error_msg}")
        traceback.print_exc()
        
        cache.set(cache_key, {
            'status': 'FAILURE',
            'error': error_msg,
            'task_id': self.request.id
        }, 600)
        
        return {'success': False, 'error': error_msg}
