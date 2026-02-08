from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.shortcuts import get_object_or_404

from core.models.models_tables import Devis, DocumentsImportes , FacturationFacture
from Facturations.Devis.services.generate_devis_sas_token import generate_devis_sas_token  # adapt to your file

import os
from dotenv import load_dotenv

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect

load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")
CONNECTION_STRING = os.getenv("CONNECTION_STRING_B")
prefix = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"

def extract_blob_path(url: str, prefix: str) -> str | None:
    """
    Extrait le chemin du blob à partir d'une URL Azure complète.
    Exemple :
    https://account.blob.core.windows.net/container/path/to/file.pdf
        ➜ path/to/file.pdf

    Retourne :
      - blob path (str) si OK
      - None si le format n'est pas valide
    """

    if not url:
        return None

    # Cas normal : URL commence bien par le préfixe Azure
    if url.startswith(prefix):
        return url[len(prefix):]

    # Fallback : URL contenant /container/
    # Exemple : https://foo/bar/container/path/file.pdf
    parts = url.split(prefix.split("/", 3)[3] + "/")  # gets "container/"
    if len(parts) > 1:
        return parts[1]

    return None

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_devis_pdf_urls(request):

    entreprise_id = request.GET.get("entreprise_id")

    if not entreprise_id:
        return JsonResponse({
            "success": False,
            "error": "entreprise_id manquant",
            "status": "error",
            "devis": []
        }, status=400)

    try:
        prefix = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"

        # 1️⃣ Get all devis for the entreprise
        devis_list = Devis.objects.filter(entreprise_0_id=entreprise_id)

        devis_with_urls = []
        urls = []

        for devis in devis_list:

            # 2️⃣ Load facture that links devis to id_doc
            facture = FacturationFacture.objects.filter(devis=devis).first()
            if not facture or not facture.id_doc:
                continue

            # 3️⃣ Load document with chemin_stockage
            try:
                doc = DocumentsImportes.objects.get(id_document=facture.id_doc)
            except DocumentsImportes.DoesNotExist:
                continue

            if not doc.chemin_stockage:
                continue

            # 4️⃣ extract blob path
            blob_path = extract_blob_path(doc.chemin_stockage, prefix)
            if not blob_path:
                continue

            # 5️⃣ generate SAS URL
            sas_url = generate_devis_sas_token(blob_path)
            if not sas_url:
                continue

            urls.append(sas_url)
            devis_with_urls.append({
                "id": devis.id,
                "numero": devis.numero,
                "pdf_url": sas_url,
            })

        return JsonResponse({
            "success": True,
            "devis": devis_with_urls,
            "urls": urls,
            "count": len(urls),
            "status": "success"
        }, status=200)

    except Exception as e:
        return JsonResponse({
            "success": False,
            "message": f"Erreur serveur: {str(e)}",
            "status": "error",
            "devis": []
        }, status=500)
