# app/achats/views.py
import os
import traceback
from rest_framework.response import Response

from dotenv import load_dotenv
from azure.storage.blob import (
    BlobServiceClient,
    ContentSettings
)
from utils.generate_corrected_sas_token import generate_corrected_sas_token
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from Ventes.services import extract_data_ventes, extract_pdf_url_ventes


load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")
CONNECTION_STRING = os.getenv("CONNECTION_STRING_B")
prefix = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"





@api_view(['GET'])
@authentication_classes([SessionAuthentication])  # Only use session auth
@permission_classes([IsAuthenticated])     
@csrf_protect
def get_ventes(request):
    """Retrieve purchase invoices with corrected SAS URLs for PDF display."""
    print("Request headers:", request.headers)
    print("Cookies:", request.COOKIES)
    print("User authentifié ?", request.user.is_authenticated)    
    try:
        current_user = request.user
        print(f"Utilisateur actuel: {current_user.username}")

        # Soit via l'utilisateur (si entreprise_id est dans le modèle)
    # 🟨 Récupère entreprise_id depuis l'URL
        entreprise_id = request.GET.get("entreprise_id")

        if entreprise_id is None:
            return Response({"error": "entreprise_id is required"}, status=400)

        try:
            entreprise_id = int(entreprise_id)
        except ValueError:
            return Response({"error": "entreprise_id must be an integer"}, status=400)

        print(f"entreprise_id tttttttttttt ID: {entreprise_id}")

        print("🔧 Azure Configuration:")
        print(f"STORAGE_ACCOUNT_NAME: {STORAGE_ACCOUNT_NAME}")
        print(f"CONTAINER_NAME: {CONTAINER_NAME}")
        print(f"ACCOUNT_KEY length: {len(ACCOUNT_KEY) if ACCOUNT_KEY else 0}")

        # Get invoices data
        ventes_data = extract_data_ventes(entreprise_id) or []
        print(f"📊 Nombre d'ventes récupérés: {len(ventes_data)}")

        # Get PDF paths
        PATHs = extract_pdf_url_ventes(entreprise_id) or []
        print(f"🔗 Nombre de PDFs trouvés: {len(PATHs)}")

        urls = []
        blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)

        for i, item in enumerate(PATHs):
            print(f"\n📄 Traitement PDF {i + 1}:")
            original_url = item.get("url", "")
            print(f"URL originale: {original_url}")

            # Extract blob path correctly
            if original_url.startswith(prefix):
                blob_path = original_url.replace(prefix, "")
            else:
                parts = original_url.split(f"/{CONTAINER_NAME}/")
                blob_path = parts[1] if len(parts) > 1 else None

            if not blob_path:
                print(f"⚠️ Impossible d'extraire blob path: {original_url}")
                continue

            blob_client = blob_service_client.get_blob_client(
                container=CONTAINER_NAME,
                blob=blob_path
            )

            if blob_client.exists():
                print("✅ Blob existe")

                # Set headers to force inline display
                try:
                    blob_client.set_http_headers(
                        content_settings=ContentSettings(
                            content_type="application/pdf",
                            content_disposition="inline"
                        )
                    )
                except Exception as header_error:
                    print(f"⚠️ Erreur headers: {header_error}")

                sas_url = generate_corrected_sas_token(blob_path)
                if sas_url:
                    urls.append(sas_url)
                    print(f"✅ SAS URL ajoutée: {sas_url[:80]}...")
                else:
                    print(f"❌ Échec génération SAS: {blob_path}")
            else:
                print(f"❌ Blob n'existe pas: {blob_path}")

        # Match URLs with factures
        factures_avec_urls = []
        for i, facture in enumerate(ventes_data):
            facture_copy = facture.copy()
            facture_copy["url"] = urls[i] if i < len(urls) else None
            factures_avec_urls.append(facture_copy)

        Response_data = {
            "entreprise_id": entreprise_id,
            "factures": factures_avec_urls,
            "url": urls,
            "status": "success",
            "count": len(ventes_data),
        }

        return Response(Response_data, status=200)
    

    except Exception as e:
        print(f"❌ Erreur lors de la récupération des achats: {e}")
        traceback.print_exc()
        return Response(
            {
                "success": False,
                "message": f"Erreur serveur: {str(e)}",
                "status": "error",
                "factures": [],
            },
            status=500,
        )
