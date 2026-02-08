# views/factures/check_pdf_status.py
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from celery.result import AsyncResult
from django.core.cache import cache

from core.models.models_tables import FacturationFacture


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def check_pdf_status(request, task_id):
    """
    Vérifie le statut de génération du PDF via le task_id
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
            
            # ✅ CORRECTION: S'assurer que le résultat contient bien les données
            if isinstance(result, dict) and result.get('success'):
                response_data['success'] = True
                response_data['pdf_url'] = result.get('pdf_url')
                response_data['facture_id'] = result.get('facture_id')
                response_data['id_doc'] = result.get('id_doc')
            else:
                # Si le résultat n'est pas correct, retourner une erreur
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


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_facture_pdf_url(request, facture_id):
    """
    Récupère l'URL du PDF d'une facture (depuis le cache ou la base)
    """
    try:
        entreprise_id = request.GET.get('entreprise_id')
        
        if not entreprise_id:
            return Response({
                "success": False,
                "error": "entreprise_id requis"
            }, status=400)
        
        # Vérifier le cache d'abord
        cache_key = f"facture_pdf_{facture_id}"
        cached_url = cache.get(cache_key)
        
        if cached_url:
            return Response({
                "success": True,
                "pdf_url": cached_url,
                "cached": True
            })
        
        # Récupérer depuis la base
        facture = FacturationFacture.objects.get(id=facture_id, entreprise_0_id=entreprise_id)
        
        if not facture.pdf_url:
            return Response({
                "success": False,
                "error": "PDF non encore généré"
            }, status=404)
        
        # Générer un nouveau SAS token
        from Facturations.Factures.services.generate_facture_sas_token import generate_facture_sas_token
        
        blob_path = facture.pdf_url.lstrip('/')
        sas_url = generate_facture_sas_token(blob_path, facture.numero)
        
        if sas_url:
            # Mettre en cache pour 1 heure
            cache.set(cache_key, sas_url, 3600)
            
            return Response({
                "success": True,
                "pdf_url": sas_url,
                "cached": False
            })
        else:
            return Response({
                "success": False,
                "error": "Échec génération SAS token"
            }, status=500)
        
    except FacturationFacture.DoesNotExist:
        return Response({
            "success": False,
            "error": "Facture introuvable"
        }, status=404)
    except Exception as e:
        return Response({
            "success": False,
            "error": str(e)
        }, status=500)