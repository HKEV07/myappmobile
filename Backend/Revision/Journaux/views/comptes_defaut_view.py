from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from Revision.Journaux.services.comptes_defaut_service import (
    get_comptes_defaut_journal,
    get_all_comptes_defaut,
    set_comptes_defaut,
    delete_comptes_defaut,
    reinitialize_ecritures_for_journal
)
from Revision.Journaux.tasks import reinitialize_ecritures_task


@api_view(["GET", "POST", "DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def comptes_defaut_view(request):
    """
    Gère GET, POST, DELETE pour /revision/journaux/comptes-defaut/
    
    GET: Récupère les comptes par défaut
    POST: Crée/met à jour les comptes par défaut
    DELETE: Supprime les comptes par défaut
    """
    
    if request.method == "GET":
        """
        GET /revision/journaux/comptes-defaut/
        
        Récupère les comptes par défaut pour un journal spécifique ou tous les journaux
        
        Paramètres:
        - journal_id (optionnel): ID du journal pour récupérer ses comptes par défaut
        - entreprise_id: ID de l'entreprise
        """
        try:
            journal_id = request.GET.get('journal_id')
            entreprise_id = request.GET.get('entreprise_id')

            if not entreprise_id:
                return Response({"error": "entreprise_id est requis"}, status=400)

            if journal_id:
                # Récupérer pour un journal spécifique
                result, status = get_comptes_defaut_journal(journal_id, entreprise_id)
                if result is None:
                    return Response({"error": "Configuration non trouvée"}, status=status)
                return Response(result, status=status)
            else:
                # Récupérer pour tous les journaux
                result, status = get_all_comptes_defaut(entreprise_id)
                return Response(result, status=status)
                
        except Exception as e:
            return Response({"error": str(e)}, status=500)
    
    elif request.method == "POST":
        """
        POST /revision/journaux/comptes-defaut/
        
        Défini ou met à jour les comptes par défaut pour un journal
        
        Body:
        {
            "journal_id": 1,
            "entreprise_id": 191,
            "compte_debit_id": 5,      (optionnel)
            "compte_credit_id": 10     (optionnel)
        }
        """
        try:
            data = request.data
            journal_id = data.get('journal_id')
            entreprise_id = data.get('entreprise_id')
            compte_debit_id = data.get('compte_debit_id')
            compte_credit_id = data.get('compte_credit_id')

            if not journal_id or not entreprise_id:
                return Response(
                    {"error": "journal_id et entreprise_id sont requis"},
                    status=400
                )

            result, status = set_comptes_defaut(
                journal_id,
                entreprise_id,
                compte_debit_id,
                compte_credit_id
            )
            
            # Si la sauvegarde a réussi, déclencher la réinitialisation asynchrone via Celery
            if status in [200, 201]:
                # Déclencher la tâche Celery sans attendre la réponse
                task = reinitialize_ecritures_task.delay(journal_id, entreprise_id)
                result['task_id'] = task.id
                result['message'] = 'Comptes par défaut sauvegardés. Réinitialisation des écritures en cours...'
                result['status'] = 'processing'
            
            return Response(result, status=status)
            
        except Exception as e:
            return Response({"error": str(e)}, status=500)
    
    elif request.method == "DELETE":
        """
        DELETE /revision/journaux/comptes-defaut/
        
        Supprime les comptes par défaut pour un journal
        
        Paramètres:
        - journal_id: ID du journal
        - entreprise_id: ID de l'entreprise
        """
        try:
            journal_id = request.GET.get('journal_id')
            entreprise_id = request.GET.get('entreprise_id')

            if not journal_id or not entreprise_id:
                return Response(
                    {"error": "journal_id et entreprise_id sont requis"},
                    status=400
                )

            result, status = delete_comptes_defaut(journal_id, entreprise_id)
            return Response(result, status=status)
            
        except Exception as e:
            return Response({"error": str(e)}, status=500)


# Nouvel endpoint pour réinitialiser les écritures avec les comptes par défaut
@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def reinitialize_ecritures_view(request):
    """
    POST /revision/journaux/reinitialize-ecritures/
    
    Réinitialise les écritures d'un journal pour utiliser les comptes par défaut configurés
    
    Body:
    {
        "journal_id": 1,
        "entreprise_id": 191
    }
    """
    try:
        data = request.data
        journal_id = data.get('journal_id')
        entreprise_id = data.get('entreprise_id')

        if not journal_id or not entreprise_id:
            return Response(
                {"error": "journal_id et entreprise_id sont requis"},
                status=400
            )

        result, status = reinitialize_ecritures_for_journal(journal_id, entreprise_id)
        return Response(result, status=status)
        
    except Exception as e:
        return Response({"error": str(e)}, status=500)


# Garder les anciennes views pour compatibilité (deprecated)
@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_comptes_defaut_view(request):
    return comptes_defaut_view(request)


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def set_comptes_defaut_view(request):
    return comptes_defaut_view(request)


@api_view(["DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def delete_comptes_defaut_view(request):
    return comptes_defaut_view(request)


# Endpoint pour consulter l'état d'une tâche Celery
@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_task_status_view(request):
    """
    GET /revision/journaux/task-status/<task_id>/
    
    Récupère l'état d'une tâche Celery de réinitialisation
    
    Paramètres:
    - task_id: ID de la tâche Celery
    """
    try:
        from celery_config import app as celery_app
        
        task_id = request.GET.get('task_id')
        
        if not task_id:
            return Response({"error": "task_id est requis"}, status=400)
        
        task = celery_app.AsyncResult(task_id)
        
        return Response({
            'task_id': task_id,
            'state': task.state,
            'result': task.result if task.state == 'SUCCESS' else None,
            'info': task.info
        }, status=200)
        
    except Exception as e:
        return Response({"error": str(e)}, status=500)
