from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from celery.result import AsyncResult
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def check_pdf_status_achats(request, task_id):
    """
    Vérifie le statut de génération du PDF via le task_id (Achats).
    Retourne l'URL SAS dès que le PDF est prêt.
    """
    try:
        logger.info(f"🔍 Vérification statut Achats - Task ID: {task_id}")
        
        task_result = AsyncResult(task_id)

        response_data = {
            "task_id": task_id,
            "status": task_result.state,
            "success": False,
        }

        if task_result.state == 'PENDING':
            logger.info(f"⏳ Tâche {task_id} en cours...")
            response_data['message'] = "Génération du PDF en cours..."

        elif task_result.state == 'SUCCESS':
            logger.info(f"✅ Tâche {task_id} terminée avec succès")
            result = task_result.result

            # ✅ Le résultat contient directement le pdf_url
            if isinstance(result, dict):
                logger.info(f"📦 Résultat de la tâche: {result}")
                
                if result.get('success') and result.get('pdf_url'):
                    response_data['success'] = True
                    response_data['pdf_url'] = result['pdf_url']
                    response_data['facture_id'] = result.get('facture_id')
                    response_data['id_doc'] = result.get('id_doc')
                    logger.info(f"🎉 PDF disponible: {result['pdf_url'][:50]}...")
                
                # ✅ Fallback : tenter de récupérer depuis le cache
                elif result.get('facture_id'):
                    facture_id = result['facture_id']
                    cache_key = f"facture_pdf_{facture_id}"
                    cached_url = cache.get(cache_key)
                    
                    if cached_url:
                        logger.info(f"📌 URL récupérée depuis le cache pour facture {facture_id}")
                        response_data['success'] = True
                        response_data['pdf_url'] = cached_url
                        response_data['facture_id'] = facture_id
                    else:
                        logger.warning(f"⚠️ Pas d'URL en cache pour facture {facture_id}")
                        response_data['status'] = 'FAILURE'
                        response_data['error'] = 'PDF non trouvé en cache'
                else:
                    logger.error(f"❌ Résultat invalide pour tâche {task_id}")
                    response_data['status'] = 'FAILURE'
                    response_data['error'] = 'Résultat de tâche invalide'
            else:
                logger.error(f"❌ Format de résultat inattendu: {type(result)}")
                response_data['status'] = 'FAILURE'
                response_data['error'] = 'Format de résultat invalide'

        elif task_result.state == 'FAILURE':
            logger.error(f"❌ Échec de la tâche {task_id}: {task_result.info}")
            response_data['success'] = False
            response_data['error'] = str(task_result.info)

        else:
            logger.warning(f"⚠️ Statut inconnu pour tâche {task_id}: {task_result.state}")
            response_data['message'] = f"Statut: {task_result.state}"

        return Response(response_data)

    except Exception as e:
        logger.exception(f"💥 Erreur lors de la vérification de {task_id}")
        return Response({
            "success": False,
            "error": str(e),
            "task_id": task_id
        }, status=500)
