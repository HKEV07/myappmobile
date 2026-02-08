from celery import shared_task
from django.core.cache import cache
from io import BytesIO
import traceback
import base64
import time
import logging

from utils.azure_storage import storage_file
from utils.generate_corrected_sas_token import generate_corrected_sas_token
from core.models.models_tables import Factures
from Utilisateurs.models import Users
from Entreprises.models import Entreprises

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def process_achat_upload_task(self, facture_id, pdf_filename, pdf_bytes_b64, user_id, entreprise_id):
    """
    Tâche Celery pour uploader le PDF d'une facture d'achat vers Azure
    et mettre à jour la facture avec `id_doc` et `pdf_url`, puis générer
    un SAS token et le mettre en cache pour un affichage en temps réel.
    """
    try:
        logger.info(f"🚀 Démarrage upload Achats PDF: {pdf_filename}")
        logger.info(f"👤 User ID: {user_id}, Entreprise ID: {entreprise_id}, Facture ID: {facture_id}")

        # ✅ Récupération des objets
        user = Users.objects.get(id=user_id)
        entreprise = Entreprises.objects.get(id=entreprise_id)

        user_denomination = getattr(user, 'denomination', None) or \
            f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip() or \
            getattr(user, 'username', '') or user.email

        # ✅ Décoder le PDF
        pdf_bytes = base64.b64decode(pdf_bytes_b64)
        pdf_file = BytesIO(pdf_bytes)
        pdf_file.name = pdf_filename

        # ✅ Upload via storage_file
        logger.info(f"☁️ Upload vers Azure: {pdf_filename}")
        operation = "achats"
        id_doc = storage_file(
            pdf_filename,
            pdf_file,
            operation,
            user_denomination.strip(),
            user_id
        )

        if not id_doc or isinstance(id_doc, tuple):
            raise Exception(f"Échec de l'upload Azure - id_doc: {id_doc}")

        blob_path = f"{user_denomination.strip()}/{operation}/{pdf_filename}"
        logger.info(f"📌 Blob path construit: {blob_path}")

        # ✅ Mettre à jour la facture AVANT de générer le SAS
        Factures.objects.filter(id=facture_id, entreprise_id=entreprise_id).update(
            doc_id=id_doc, 
            document_source=blob_path
        )
        logger.info(f"💾 Facture {facture_id} mise à jour - doc_id: {id_doc}")

        # ✅ Générer le SAS token (avec retry pour disponibilité du blob)
        logger.info(f"🔐 Génération du SAS token pour: {blob_path}")
        max_retries = 10
        retry_delay = 1
        sas_url = None

        for attempt in range(max_retries):
            sas_url = generate_corrected_sas_token(blob_path)
            if sas_url:
                logger.info(f"✅ SAS généré avec succès après {attempt + 1} tentative(s)")
                break
            if attempt < max_retries - 1:
                logger.warning(f"⏳ Tentative {attempt + 1}/{max_retries} - attente {retry_delay}s...")
                time.sleep(retry_delay)

        if not sas_url:
            error_msg = f"Blob non disponible après {max_retries} tentatives"
            logger.error(f"❌ {error_msg}")
            raise Exception(error_msg)

        # ✅ Stocker l'URL dans le cache (24 heures)
        cache_key = f"facture_pdf_{facture_id}"
        cache.set(cache_key, sas_url, 86400)
        logger.info(f"📦 URL mise en cache: {cache_key}")

        logger.info(f"🎉 PDF uploadé et SAS généré pour facture {facture_id}")
        logger.info(f"🔗 URL SAS: {sas_url[:100]}...")

        # ✅ IMPORTANT : Retourner un dictionnaire avec success=True et pdf_url
        return {
            'success': True,
            'pdf_url': sas_url,
            'facture_id': facture_id,
            'id_doc': id_doc,
            'blob_path': blob_path,
            'task_id': self.request.id
        }

    except Users.DoesNotExist:
        error_msg = f"Utilisateur {user_id} introuvable"
        logger.error(f"❌ {error_msg}")
        return {'success': False, 'error': error_msg}
    
    except Entreprises.DoesNotExist:
        error_msg = f"Entreprise {entreprise_id} introuvable"
        logger.error(f"❌ {error_msg}")
        return {'success': False, 'error': error_msg}
    
    except Exception as e:
        error_msg = f"Erreur upload Achat PDF: {str(e)}"
        logger.error(f"❌ {error_msg}")
        logger.exception("Détails de l'erreur:")
        return {'success': False, 'error': error_msg}
