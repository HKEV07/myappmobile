# app/achats/views.py
import requests
from io import BytesIO
from django.http import JsonResponse, HttpResponse
from rest_framework.decorators import api_view, authentication_classes, permission_classes

from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect

@api_view(['GET'])  # or ['POST'], whatever your method is
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def download_pdf(request):
    """
    Vue sécurisée pour télécharger un fichier PDF depuis une URL.
    Utilise JWT pour l'authentification.
    """
    # Récupérer l'URL du fichier depuis les paramètres GET
    file_url = request.GET.get("url")
    if not file_url:
        return JsonResponse(
            {"error": "Le paramètre 'url' est requis"},
            status=400
        )

    try:
        # Télécharger le fichier depuis l'URL
        response = requests.get(file_url)
        if response.status_code != 200:
            return JsonResponse(
                {"error": "Impossible de télécharger le fichier depuis l'URL fournie"},
                status=400
            )

        # Préparer le fichier PDF pour le téléchargement
        pdf_data = BytesIO(response.content)

        # Créer une réponse HTTP avec le PDF en pièce jointe
        http_response = HttpResponse(pdf_data.getvalue(), content_type="application/pdf")
        http_response["Content-Disposition"] = 'attachment; filename="facture.pdf"'
        return http_response

    except requests.exceptions.RequestException as e:
        return JsonResponse(
            {"error": f"Erreur lors du téléchargement du fichier: {str(e)}"},
            status=500
        )
