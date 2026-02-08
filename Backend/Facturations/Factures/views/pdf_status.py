# Facturations/Factures/views/pdf_status.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from celery.result import AsyncResult
from django.core.cache import cache


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_pdf_status(request, task_id):
    """
    Vérifie le statut de génération d'un PDF
    """
    try:
        task_result = AsyncResult(task_id)
        
        if task_result.ready():
            result = task_result.result
            
            if isinstance(result, dict) and result.get('success'):
                return Response({
                    'status': 'SUCCESS',
                    'pdf_url': result.get('pdf_url'),
                    'facture_id': result.get('facture_id'),
                    'id_doc': result.get('id_doc')
                })
            else:
                return Response({
                    'status': 'FAILURE',
                    'error': result.get('error', 'Erreur inconnue')
                }, status=500)
        else:
            return Response({
                'status': 'PENDING',
                'progress': 50
            })
            
    except Exception as e:
        return Response({
            'status': 'FAILURE',
            'error': str(e)
        }, status=500)
