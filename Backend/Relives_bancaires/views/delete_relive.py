from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from django.shortcuts import get_object_or_404
from django.core.cache import cache

from core.models.models_tables import Releve
from utils.response_utils import success_response, error_response
from Relives_bancaires.tasks import process_releve_delete_task


@api_view(["DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def supprimer_releve(request, releve_id):
    """
    Lance la suppression asynchrone d'un relevé bancaire via Celery.
    Retourne immédiatement une réponse au frontend pendant que la suppression
    s'effectue en arrière-plan.
    """
    try:
        user = request.user
        entreprise_id = request.query_params.get("entreprise_id")
        
        if not entreprise_id:
            return error_response("Entreprise non spécifiée", 400)
        
        entreprise_id = int(entreprise_id)
        
        print(f"🔒 Utilisateur connecté: {user.email}")
        print(f"🏢 Entreprise ID: {entreprise_id}")
        print(f"🗑️ Demande de suppression du relevé ID: {releve_id}")
        
        # 1️⃣ Vérifier que le relevé existe (validation rapide)
        releve = get_object_or_404(Releve, id=releve_id)
        print(f"✅ Relevé trouvé: {releve}")
        
        # 2️⃣ Vérification rapide de l'appartenance à l'entreprise
        compte = getattr(releve, "compte_bancaire", None)
        if compte and compte.entreprise and compte.entreprise.id != entreprise_id:
            print(f"❌ Accès refusé: entreprise {compte.entreprise.id} != {entreprise_id}")
            return error_response("Non autorisé à supprimer ce relevé", 403)
        
        # 3️⃣ Lancer la tâche Celery asynchrone
        task = process_releve_delete_task.delay(
            releve_id=releve_id,
            entreprise_id=entreprise_id,
            user_email=user.email
        )
        
        print(f"🚀 Tâche Celery lancée: {task.id}")
        
        # 4️⃣ Stocker le task_id dans le cache pour permettre le suivi
        cache_key = f"releve_delete_task_{releve_id}"
        cache.set(cache_key, {
            'task_id': task.id,
            'status': 'PENDING',
            'releve_id': releve_id,
            'user_email': user.email
        }, 300)  # 5 minutes
        
        # 5️⃣ Retourner immédiatement la réponse au frontend
        return Response({
            "success": True,
            "message": "Suppression du relevé en cours",
            "releve_id": releve_id,
            "task_id": task.id,
            "status": "PENDING"
        }, status=202)
        
    except Releve.DoesNotExist:
        return error_response("Relevé introuvable", 404)
        
    except ValueError:
        return error_response("ID d'entreprise invalide", 400)
        
    except Exception as e:
        print(f"❌ Erreur lors de la demande de suppression: {e}")
        import traceback
        traceback.print_exc()
        return error_response(f"Erreur interne du serveur: {str(e)}", 500)


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def check_deletion_status(request, releve_id):
    """
    Endpoint pour vérifier le statut de la suppression d'un relevé.
    
    Args:
        releve_id: ID du relevé
        
    Returns:
        Status de la tâche de suppression (PENDING, SUCCESS, FAILURE)
    """
    try:
        from celery.result import AsyncResult
        
        cache_key = f"releve_delete_task_{releve_id}"
        task_info = cache.get(cache_key)
        
        if not task_info:
            return Response({
                "success": False,
                "error": "Aucune tâche de suppression trouvée pour ce relevé",
                "status": "NOT_FOUND"
            }, status=404)
        
        task_id = task_info.get('task_id')
        task_result = AsyncResult(task_id)
        
        # États Celery standards
        state = task_result.state  # PENDING, STARTED, SUCCESS, FAILURE, RETRY, REVOKED
        
        response_data = {
            'success': True,
            'releve_id': releve_id,
            'task_id': task_id,
            'status': state,
        }
        
        # Si la tâche est terminée
        if task_result.ready():
            if task_result.successful():
                result = task_result.result
                if isinstance(result, dict):
                    response_data.update({
                        'message': result.get('message', 'Suppression réussie'),
                        'mouvements_supprimes': result.get('mouvements_supprimes', 0),
                        'ecritures_supprimees': result.get('ecritures_supprimees', 0),
                    })
                    
                # Nettoyer le cache si terminé avec succès
                cache.delete(cache_key)
            else:
                # Échec de la tâche
                response_data.update({
                    'status': 'FAILURE',
                    'error': str(task_result.result) if task_result.result else 'Erreur inconnue'
                })
                cache.delete(cache_key)
        elif state == 'PENDING':
            response_data['message'] = 'Suppression en attente de traitement'
        elif state == 'STARTED':
            response_data['message'] = 'Suppression en cours...'
        
        return Response(response_data, status=200)
        
    except Exception as e:
        print(f"❌ Erreur lors de la vérification du statut: {e}")
        import traceback
        traceback.print_exc()
        return Response({
            "success": False,
            "error": str(e),
            "status": "ERROR"
        }, status=500)
