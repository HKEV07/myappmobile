from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from celery.result import AsyncResult
from django.core.cache import cache

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def check_pdf_status(request, task_id):
    """
    Vérifie le statut de génération du PDF via le task_id (Ventes).
    """
    try:
        task_result = AsyncResult(task_id)

        response_data = {
            "task_id": task_id,
            "status": task_result.state,
        }

        if task_result.state == 'PENDING':
            response_data['message'] = "Génération du PDF en cours..."

        elif task_result.state == 'SUCCESS':
            result = task_result.result

            # Si le résultat contient directement le pdf_url
            if isinstance(result, dict) and result.get('success'):
                response_data['success'] = True
                response_data['pdf_url'] = result.get('pdf_url')
                response_data['facture_id'] = result.get('facture_id')
                response_data['id_doc'] = result.get('id_doc')
            else:
                # tenter de récupérer depuis le cache si la tâche n'a pas renvoyé un dict complet
                facture_id = None
                if isinstance(result, dict) and result.get('facture_id'):
                    facture_id = result.get('facture_id')
                else:
                    facture_id = request.GET.get('facture_id')

                if facture_id:
                    cache_key = f"facture_pdf_{facture_id}"
                    cached_url = cache.get(cache_key)
                    if cached_url:
                        response_data['success'] = True
                        response_data['pdf_url'] = cached_url
                        response_data['facture_id'] = facture_id
                    else:
                        response_data['status'] = 'FAILURE'
                        response_data['success'] = False
                        response_data['error'] = 'Résultat de tâche invalide et pas de cache trouvé'
                else:
                    response_data['status'] = 'FAILURE'
                    response_data['success'] = False
                    response_data['error'] = 'Résultat de tâche invalide'

        elif task_result.state == 'FAILURE':
            response_data['success'] = False
            response_data['error'] = str(task_result.info)

        return Response(response_data)

    except Exception as e:
        return Response({
            "success": False,
            "error": str(e)
        }, status=500)
