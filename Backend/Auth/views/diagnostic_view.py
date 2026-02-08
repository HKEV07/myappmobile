"""
Endpoint de diagnostic pour vérifier l'extraction du token CSRF
"""
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.middleware.csrf import get_token
import json


@api_view(["GET"])
def csrf_diagnostic(request):
    """
    Endpoint pour diagnostiquer le token CSRF
    Retourne:
    1. Le token généré
    2. Ses propriétés (longueur, etc.)
    3. Les cookies
    """
    token = get_token(request)
    
    # Informations de diagnostic
    diagnostic_data = {
        "status": "ok",
        "token": {
            "value": token,
            "length": len(token),
            "type": str(type(token)),
            "is_empty": len(token) == 0,
            "is_valid_length": len(token) >= 64,
        },
        "cookies": {
            "csrftoken_in_response": "csrftoken" in request.COOKIES,
            "csrftoken_value_from_cookies": request.COOKIES.get("csrftoken", "NOT_SET"),
        },
        "request_meta": {
            "HTTP_X_CSRFTOKEN": request.META.get("HTTP_X_CSRFTOKEN", "NOT_SET"),
            "HTTP_X_CSRF_TOKEN": request.META.get("HTTP_X_CSRF_TOKEN", "NOT_SET"),
            "CSRF_COOKIE": request.META.get("CSRF_COOKIE", "NOT_SET"),
        },
        "response_format": {
            "key_used": "csrftoken",
            "json_structure": {
                "detail": "CSRF cookie set",
                "csrftoken": "token_will_be_here"
            }
        },
        "notes": [
            "This endpoint returns the CSRF token in the response with key 'csrftoken'",
            "Extract it with: csrfData.csrftoken",
            "Token length should be 64 characters",
            "Token should be alphanumeric"
        ]
    }
    
    return Response(diagnostic_data)
