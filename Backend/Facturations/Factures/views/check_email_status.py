# Facturations/Factures/views/check_email_status.py

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.core.cache import cache
from celery.result import AsyncResult


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def check_facture_email_status(request, facture_id):
    """
    Vérifie le statut de l'envoi d'email pour une facture
    
    Statuts possibles:
    - PENDING: En attente de traitement
    - STARTED: Traitement en cours
    - SUCCESS: Envoyé avec succès
    - FAILURE: Échec de l'envoi
    - NOT_FOUND: Aucun envoi en cours
    
    Exemple d'utilisation:
    GET /api/Facturations/Factures/123/email-status/?entreprise_id=1
    
    Réponse:
    {
        "success": true,
        "status": "SUCCESS",
        "message": "Email envoyé avec succès à client@example.com",
        "client_email": "client@example.com",
        "task_id": "abc123-def456",
        "facture_id": 123
    }
    """
    entreprise_id = request.GET.get("entreprise_id")
    
    if not entreprise_id:
        return Response(
            {"success": False, "error": "Entreprise ID requis"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Récupérer le statut depuis le cache
    cache_key = f"facture_email_status_{facture_id}"
    email_status = cache.get(cache_key)
    
    print(f"🔍 Vérification statut email pour facture {facture_id}")
    print(f"💾 Statut cache: {email_status}")
    
    if not email_status:
        # ⭐ Aucun envoi en cours ou terminé récemment
        return Response(
            {
                "success": True,
                "status": "NOT_FOUND",
                "message": "Aucun envoi en cours ou récent pour cette facture",
                "facture_id": facture_id
            },
            status=status.HTTP_200_OK
        )
    
    # ⭐ Si on a un task_id, vérifier l'état réel de la tâche Celery
    task_id = email_status.get("task_id")
    if task_id:
        try:
            result = AsyncResult(task_id)
            celery_state = result.state
            
            print(f"📊 État Celery pour task {task_id}: {celery_state}")
            
            # ⭐ CRITIQUE : Si Celery dit SUCCESS, mettre à jour le cache immédiatement
            if celery_state == "SUCCESS":
                # Récupérer le résultat de la tâche
                task_result = result.result
                
                if isinstance(task_result, dict) and task_result.get('success'):
                    # ⭐ FORCER LA MISE À JOUR DU CACHE
                    updated_status = {
                        'status': 'SUCCESS',
                        'message': task_result.get('message', 'Email envoyé avec succès'),
                        'client_email': task_result.get('client_email'),
                        'task_id': task_id
                    }
                    
                    cache.set(cache_key, updated_status, 600)  # 10 minutes
                    email_status = updated_status
                    
                    print(f"✅ Cache forcé à SUCCESS depuis Celery result")
                else:
                    # Même si pas de résultat détaillé, mettre SUCCESS
                    email_status["status"] = "SUCCESS"
                    email_status["message"] = "Email envoyé avec succès"
                    cache.set(cache_key, email_status, 600)
                    
            elif celery_state == "PENDING":
                email_status["status"] = "PENDING"
                email_status["message"] = "En attente de traitement..."
            elif celery_state == "STARTED":
                email_status["status"] = "STARTED"
                if "message" not in email_status:
                    email_status["message"] = "Traitement en cours..."
            elif celery_state == "FAILURE":
                email_status["status"] = "FAILURE"
                email_status["error"] = str(result.info) if result.info else "Erreur inconnue"
                cache.set(cache_key, email_status, 600)
                
        except Exception as e:
            print(f"⚠️ Erreur lors de la vérification de la tâche Celery: {str(e)}")
    
    # Retourner le statut
    return Response(
        {
            "success": True,
            "status": email_status.get("status"),
            "message": email_status.get("message"),
            "error": email_status.get("error"),
            "client_email": email_status.get("client_email"),
            "task_id": email_status.get("task_id"),
            "facture_id": facture_id
        },
        status=status.HTTP_200_OK
    )