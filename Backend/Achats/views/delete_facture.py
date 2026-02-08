# app/achats/views.py
import os
import re
from django.http import JsonResponse
from urllib.parse import unquote

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from dotenv import load_dotenv

from Achats.services.delete_facture_service import delete_facture_service
load_dotenv()

CONNECTION_STRING = os.getenv("CONNECTION_STRING_B")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")

@api_view(['DELETE'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def delete_facture(request, file_url):
    try:
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"error": "entreprise_id est requis"}, status=400)

        decoded_url = unquote(unquote(file_url))

        result = delete_facture_service(decoded_url, int(entreprise_id))

        return JsonResponse(result, status=200)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)

