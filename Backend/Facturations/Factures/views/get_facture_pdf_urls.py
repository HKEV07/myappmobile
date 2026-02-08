from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import FacturationFacture, DocumentsImportes
from Facturations.Factures.services.generate_facture_sas_token import generate_facture_sas_token

import os
from dotenv import load_dotenv
load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_facture_pdf_urls(request):
    try:
        # 🔹 Récupération entreprise
        entreprise_id = request.query_params.get('entreprise_id')
        if not entreprise_id:
            return Response({
                "success": False,
                "error": "entreprise_id manquant",
                "status": "error",
                "factures": []
            }, status=status.HTTP_400_BAD_REQUEST)

        print(f"🔧 Récupération URLs PDF factures pour entreprise: {entreprise_id}")

        # 🔹 Récupération des factures avec PDF disponible
        factures = FacturationFacture.objects.filter(
            entreprise_0_id=entreprise_id,
            id_doc__isnull=False
        ).values("id", "numero", "id_doc")

        urls = []
        factures_with_urls = []

        for f in factures:
            facture_id = f["id"]
            numero = f["numero"]
            id_doc = f["id_doc"]

            # 🔹 Récupération du document associé
            doc = DocumentsImportes.objects.filter(
                id_document=id_doc
            ).first()

            if not doc:
                print(f"⚠️ Document non trouvé pour facture {numero}")
                continue

            original_url = doc.chemin_stockage
            print(f"📄 Traitement PDF facture {numero}: {original_url}")

            # 🔹 Extraction du blob path
            prefix = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"

            if original_url.startswith(prefix):
                blob_path = original_url.replace(prefix, "")
            else:
                parts = original_url.split(f"/{CONTAINER_NAME}/")
                if len(parts) > 1:
                    blob_path = parts[1]
                else:
                    print(f"⚠️ Impossible d'extraire blob path: {original_url}")
                    continue

            # 🔹 Génération URL SAS
            sas_url = generate_facture_sas_token(blob_path, numero)

            if sas_url:
                urls.append(sas_url)
                factures_with_urls.append({
                    "id": str(facture_id),
                    "numero": numero,
                    "pdf_url": sas_url
                })
                print(f"✅ URL SAS ajoutée pour facture {numero}")
            else:
                print(f"❌ Échec génération SAS pour facture {numero}")

        print(f"📋 Nombre d'URLs factures générées: {len(urls)}")

        return Response({
            "success": True,
            "factures": factures_with_urls,
            "urls": urls,
            "count": len(urls),
            "status": "success"
        }, status=status.HTTP_200_OK)

    except Exception as e:
        print(f"❌ Erreur lors de la récupération des URLs factures: {str(e)}")
        return Response({
            "success": False,
            "message": f"Erreur serveur: {str(e)}",
            "status": "error",
            "factures": []
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
