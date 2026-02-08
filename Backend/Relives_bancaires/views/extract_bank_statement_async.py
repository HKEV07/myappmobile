"""
Endpoint asynchrone pour l'extraction des relevés bancaires.
Utilise Celery pour ne pas bloquer le frontend.
"""
import json
import logging
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from django.core.cache import cache
from Relives_bancaires.tasks_extract_releve import extract_releve_task

logger = logging.getLogger(__name__)


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def extract_bank_statement_async(request):
    """
    ⭐ NOUVEAU ENDPOINT ASYNCHRONE:
    Lance le traitement d'un relevé bancaire EN ARRIÈRE-PLAN via Celery.
    Retourne IMMÉDIATEMENT un task_id sans bloquer le frontend.
    
    Request body:
    {
        "pdf": <file>,
        "FileName": "releve_2024-01-15.pdf",
        "user_info": <json>
    }
    
    Response (200):
    {
        "success": true,
        "task_id": "abc-123-def",
        "message": "Import lancé en arrière-plan"
    }
    """
    try:
        # 1. Valider le fichier PDF
        pdf_file = request.FILES.get("pdf")
        if not pdf_file:
            return Response({"error": "No PDF provided"}, status=400)

        # 2. Extraire les infos utilisateur
        user_info_raw = request.POST.get("user_info")
        if not user_info_raw:
            return Response({"error": "Missing user_info"}, status=400)

        try:
            user_info = json.loads(user_info_raw)
            entreprise_id = request.POST.get("entreprise_id") or user_info["user"]["entreprise_id"]
            if not entreprise_id:
                return Response({"error": "Missing entreprise_id"}, status=400)
            
            try:
                entreprise_id = int(entreprise_id)
            except (ValueError, TypeError):
                return Response({"error": "Invalid entreprise_id format"}, status=400)
            
            current_user_id = user_info["user"]["id"]
            current_user_name = user_info["user"]["denomination"]
        except (json.JSONDecodeError, KeyError) as e:
            return Response({"error": f"Invalid user_info format: {str(e)}"}, status=400)

        # 3. Récupérer le nom du fichier
        pdf_filename = request.POST.get("FileName")
        if not pdf_filename:
            return Response({"error": "FileName manquant"}, status=400)

        # 4. Lire le contenu du PDF
        pdf_file.seek(0)
        pdf_bytes = pdf_file.read()

        # 5. ⭐ LANCER LA TÂCHE CELERY IMMÉDIATEMENT (asynchrone)
        task = extract_releve_task.delay(
            pdf_filename=pdf_filename,
            pdf_bytes=pdf_bytes,
            user_id=current_user_id,
            user_name=current_user_name,
            entreprise_id=entreprise_id,
            original_filename=pdf_file.name,
            user_email=user_info.get("user", {}).get("email", "")
        )

        print(f"🚀 Tâche Celery lancée: {task.id} pour fichier {pdf_filename}")

        # 6. Retourner IMMÉDIATEMENT la réponse avec task_id
        return Response({
            "success": True,
            "task_id": task.id,
            "message": f"Import en cours pour {pdf_filename}",
            "status": "processing"
        }, status=202)  # 202 = Accepted (asynchrone)

    except Exception as e:
        print(f"❌ Erreur dans extract_bank_statement_async: {e}")
        import traceback
        traceback.print_exc()
        return Response({"error": str(e)}, status=500)


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def check_releve_import_status(request):
    """
    Endpoint pour vérifier le statut d'un import de relevé en cours.
    En mode EAGER Celery, on retourne simplement 'processing' jusqu'à ce que
    le cache soit mis à jour avec le résultat final.
    """
    task_id = request.GET.get("task_id")
    if not task_id:
        return Response({"error": "task_id parameter required"}, status=400)

    try:
        # Chercher le statut dans le cache (mis à jour par la tâche)
        cached_status = cache.get(f"releve_import_status_{task_id}")
        if cached_status:
            return Response(cached_status, status=200)
        
        # Si rien en cache, retourner un statut "en cours"
        # (car en EAGER mode, la tâche s'exécute immédiatement)
        return Response({
            "task_id": task_id,
            "status": "processing",
            "progress": 50,
            "message": "Import en cours de traitement..."
        }, status=200)

    except Exception as e:
        logger.error(f"❌ Erreur check_releve_import_status: {e}", exc_info=True)
        return Response({
            "error": "Erreur lors de la récupération du statut",
            "task_id": task_id,
            "status": "error"
        }, status=500)
