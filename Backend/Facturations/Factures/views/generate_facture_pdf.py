from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.http import FileResponse
from io import BytesIO
import json
from datetime import datetime

from Facturations.Devis.services.pdf_generator_service import generate_Facture_pdf


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def generate_facture_pdf(request):
    """
    Génère un PDF de facture avec thème, couleurs et filigrane.
    """
    try:
        data = request.data
        
        if not data:
            return Response({"error": "Aucune donnée fournie"}, status=400)

        facture_data = {
            'numero': data.get('invoiceNumber', ''),
            'date': data.get('invoiceDate', datetime.now().strftime('%Y-%m-%d')),
            'intitule': data.get('invoiceTitle', ''),
            'type': data.get('invoiceType', 'Facture'),
            'reglement': data.get('paymentTerms', '30 jours'),
            'remise': data.get('discountPercent', 0),
            'sous_total_ht': data.get('totalHT', 0),
            'remise_global': data.get('discountAmount', 0),
            'montant_ht': data.get('totalHTAfterDiscount', 0),
            'montant_ttc': data.get('totalTTCAfterDiscount', 0),
            'currency': data.get('currency', 'MAD'),
            'logo': data.get('logo'),
            'theme': data.get('theme', 'standard'),
            'primaryColor': data.get('primaryColor', '#3b82f6'),
            'themeProperties': data.get('themeProperties', {}),
            'showTVA': data.get('showTVA', True),
            'showIntitule': data.get('showIntitule', True),
            'showDueDate': data.get('showDueDate', True),
            'showEchance': data.get('showEchance', True),

            # Filigrane
            'showWatermark': data.get('showWatermark', True),
            'watermarkOpacity': data.get('watermarkOpacity', 0.05),
            'watermarkSize': data.get('watermarkSize', 40),
            'watermarkGrayscale': data.get('watermarkGrayscale', False),

            "client": {
                "name": data.get("client", {}).get("name", ""),
                "address": data.get("client", {}).get("address", ""),
                "complement": data.get("client", {}).get("complement", ""),
                "postalCode": data.get("client", {}).get("postalCode", ""),
                "city": data.get("client", {}).get("city", ""),
                "country": data.get("client", {}).get("country", "Maroc"),
                "ice": data.get("client", {}).get("ice", ""),
                "telephone": data.get("client", {}).get("telephone", ""),
            },

            "entreprise": {
                "nom": data.get("entreprise", {}).get("company_name", ""),
                "adresse": data.get("entreprise", {}).get("address", ""),
                "code_postal": data.get("entreprise", {}).get("postal_code", ""),
                "ville": data.get("entreprise", {}).get("city", ""),
                "pays": data.get("entreprise", {}).get("country", ""),
                "telephone": data.get("entreprise", {}).get("phone", ""),
                "email": data.get("entreprise", {}).get("email", ""),
                "ice": data.get("entreprise", {}).get("siret", ""),
                "id_fiscale": data.get("entreprise", {}).get("tva_intracom", ""),
                "rc": data.get("entreprise", {}).get("rc", ""),
                "tp": data.get("entreprise", {}).get("tp", ""),
                "rib": data.get("entreprise", {}).get("rib", ""),
                "code_swift": data.get("entreprise", {}).get("code_swift", ""),
            },

            'items': data.get('items', [])
        }

        print("📄 Données facture pour PDF :", json.dumps(facture_data, indent=2))

        pdf_content = generate_Facture_pdf(facture_data)

        buffer = BytesIO(pdf_content)
        filename = f"Facture_{facture_data['numero'].replace('/', '_')}.pdf"

        return FileResponse(buffer, as_attachment=True, filename=filename, content_type="application/pdf")

    except Exception as e:
        print(f"❌ Erreur PDF : {e}")
        return Response({"error": f"Erreur génération PDF : {str(e)}"}, status=500)
