from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from rest_framework.response import Response
from rest_framework import status

from Facturations.Devis.services.pdf_generator_service import generate_devis_pdf
from utils.azure_storage import storage_file  # ✔️ correct path

from io import BytesIO
import base64
temp_storage = {}  # Pour capturer les infos de stockage temporairement

@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def generate_devis_pdf_view(request):
    """
    Génère un PDF du devis, le stocke sur Azure et retourne id_doc + pdf base64 + URL Azure.
    """

    try:
        data = request.data

        if not data:
            return Response(
                {"success": False, "error": "Aucune donnée fournie"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # ✔️ Toujours prendre l'utilisateur authentifié (sécurité)
        user_denomination = getattr(request.user, "name", "utilisateur")
        user_id = request.user.id

        store_on_azure = data.get("store_on_azure", True)

        numero = data.get("invoiceNumber", "SansNum")
        safe_filename = f"Devis_{str(numero).replace('/', '_')}.pdf"

        # ✔️ Données envoyées au générateur PDF
        pdf_data = {
            "numero": numero,
            "date": data.get("invoiceDate", ""),
            "intitule": data.get("invoiceTitle", ""),
            "type": data.get("invoiceType", "devis"),
            "reglement": data.get("paymentTerms", "30 jours"),
            "remise": float(data.get("discountPercent", 0)),
            "sous_total_ht": float(data.get("totalHT", 0)),
            "remise_global": float(data.get("discountAmount", 0)),
            "montant_ht": float(data.get("totalHTAfterDiscount", 0)),
            "montant_ttc": float(data.get("totalTTCAfterDiscount", 0)),
            "logo": data.get("logo"),
            "theme": data.get("theme", "standard"),
            "primaryColor": data.get("primaryColor", "#3b82f6"),
            "showTVA": data.get("showTVA", True),
            "showIntitule": data.get("showIntitule", True),
            "showDueDate": data.get("showDueDate", True),
            "showEchance": data.get("showEchance", True),
            "currency": data.get("currency", "MAD"),
            "showWatermark": data.get("showWatermark", True),
            "watermarkOpacity": data.get("watermarkOpacity", 0.05),
            "watermarkSize": data.get("watermarkSize", 40),
            "watermarkGrayscale": data.get("watermarkGrayscale", False),
            "client": data.get("client", {}),
            "items": data.get("items", []),
            "entreprise": data.get("entreprise", {})
        }

        # ✔️ Génération du PDF
        pdf_bytes = generate_devis_pdf(pdf_data)

        # ⭐ STOCKAGE AZURE
        pdf_url = None
        id_doc = None

        if store_on_azure:
            try:
                pdf_file = BytesIO(pdf_bytes)
                pdf_file.name = safe_filename

                # storage_file() doit retourner (id_doc, url)
                id_doc, pdf_url = storage_file(
                    file=pdf_file,
                    operation="devis",
                    user_denomination=user_denomination,
                    user_id=user_id
                )

            except Exception as azure_err:
                print(f"⚠️ Erreur stockage Azure: {azure_err}")
                pdf_url = None
                id_doc = None

        # ⭐ PDF en base64
        pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")

        return Response({
            "success": True,
            "pdf_data": pdf_base64,
            "pdf_url": pdf_url,
            "id_doc": id_doc,
            "filename": safe_filename
        }, status=status.HTTP_200_OK)

    except Exception as e:
        print(f"❌ Erreur PDF: {e}")
        return Response(
            {"success": False, "error": f"Erreur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
