from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse
from django.core.cache import cache
from celery.result import AsyncResult

from core.models.models_tables import Devis


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def check_pdf_status(request, devis_id):
    """
    Vérifie l'état de génération du PDF d'un devis
    """
    try:
        entreprise_id = request.GET.get("entreprise_id") or request.headers.get("Entreprise-ID")
        
        if not entreprise_id:
            return JsonResponse({
                "success": False,
                "error": "Entreprise ID requis"
            }, status=400)

        # Vérifier que le devis existe
        try:
            devis = Devis.objects.get(id=devis_id, entreprise_0_id=entreprise_id)
        except Devis.DoesNotExist:
            return JsonResponse({
                "success": False,
                "error": "Devis introuvable"
            }, status=404)

        # Vérifier si le PDF est déjà en cache
        cache_key = f"devis_pdf_{devis_id}"
        cached_url = cache.get(cache_key)
        
        if cached_url:
            return JsonResponse({
                "success": True,
                "status": "completed",
                "pdf_url": cached_url,
                "devis_id": devis_id
            })

        # Récupérer le task_id depuis le cache
        task_id = cache.get(f"devis_task_{devis_id}")
        
        if not task_id:
            # Pas de tâche en cours, vérifier si le PDF existe déjà dans la base
            if devis.id_doc and devis.pdf_url:
                return JsonResponse({
                    "success": True,
                    "status": "completed",
                    "pdf_url": None,  # Sera généré par get_devis_pdf
                    "devis_id": devis_id,
                    "message": "PDF déjà disponible"
                })
            
            return JsonResponse({
                "success": False,
                "status": "not_found",
                "message": "Aucune génération en cours"
            }, status=404)

        # Vérifier l'état de la tâche Celery
        task_result = AsyncResult(task_id)
        
        if task_result.ready():
            if task_result.successful():
                result = task_result.result
                return JsonResponse({
                    "success": True,
                    "status": "completed",
                    "pdf_url": result.get('pdf_url'),
                    "devis_id": devis_id,
                    "task_id": task_id
                })
            else:
                return JsonResponse({
                    "success": False,
                    "status": "failed",
                    "error": str(task_result.result),
                    "task_id": task_id
                }, status=500)
        else:
            return JsonResponse({
                "success": True,
                "status": "processing",
                "message": "Génération du PDF en cours...",
                "task_id": task_id,
                "devis_id": devis_id
            })

    except Exception as e:
        print(f"❌ Erreur vérification statut PDF: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            "success": False,
            "error": str(e)
        }, status=500)