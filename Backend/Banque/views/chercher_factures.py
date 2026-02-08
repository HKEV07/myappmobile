from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from azure.storage.blob import BlobServiceClient, ContentSettings
import json , os
from dotenv import load_dotenv
from utils.generate_corrected_sas_token import generate_corrected_sas_token
from Banque.services.chercher_factures import chercher_facturees
from Banque.services.extract_pdf_url_factures import extract_pdf_url_factures

load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")
CONNECTION_STRING = os.getenv("CONNECTION_STRING_B")

# CORRECTION 1: Utiliser le bon nom de compte dans le prefix
prefix = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"
@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def chercher_factures(request):
    current_user = request.user

    data = request.data
    type_transaction = data.get("type")
    entreprise_id =request.query_params.get("entreprise_id")

    if type_transaction == "achat":
        facture_type = "achat"
    elif type_transaction == "vente":
        facture_type = "vente"
    else:
        return Response({"error": "Type de transaction inconnu"}, status=400)

    try:
        # Récupérer les factures depuis la base
        factuers_data = chercher_facturees(facture_type, entreprise_id)

        # Extraire les URLs PDF
        urls = []
        PATHs = extract_pdf_url_factures(facture_type, entreprise_id)

        for i, item in enumerate(PATHs):
            original_url = item.get("url")
            if not original_url:
                continue

            # Extraire le blob_path
            if original_url.startswith(prefix):
                blob_path = original_url.replace(prefix, "")
            else:
                parts = original_url.split(f"/{CONTAINER_NAME}/")
                blob_path = parts[1] if len(parts) > 1 else None
            if not blob_path:
                continue

            # Vérifier que le blob existe et générer SAS
            try:
                blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
                blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=blob_path)
                if blob_client.exists():
                    blob_client.set_http_headers(content_settings=ContentSettings(
                        content_type="application/pdf",
                        content_disposition="inline"
                    ))
                    sas_url = generate_corrected_sas_token(blob_path)
                    if sas_url:
                        urls.append(sas_url)
            except Exception:
                continue

        # Associer les URLs aux factures
        factures_avec_urls = []
        for i, facture in enumerate(factuers_data):
            facture_copy = facture.copy()
            facture_copy["url"] = urls[i] if i < len(urls) else None
            factures_avec_urls.append(facture_copy)

        response_data = {
            'user': current_user.email,
            'factures': factures_avec_urls,
            'url': urls,
            'status': 'success',
            'count': len(factuers_data)
        }

        return Response(response_data)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({
            'success': False,
            'message': f'Erreur serveur: {str(e)}',
            'status': 'error',
            'factures': []
        }, status=500)
