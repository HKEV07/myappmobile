"""
Vue de test simple pour vérifier que le module fonctionne
Fichier : cabinet/views_test.py
"""
from django.http import JsonResponse

def test_cabinet_api(request):
    """Vue de test simple"""
    return JsonResponse({
        'status': 'success',
        'message': 'Le module Cabinet fonctionne !',
        'endpoints': [
            '/api/cabinet/cabinets/',
            '/api/cabinet/entreprises/',
            '/api/cabinet/collaborateurs/',
        ]
    })