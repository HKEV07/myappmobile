from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from django.http import FileResponse, Http404
from io import BytesIO
import json

from core.models.models_tables import FacturationFacture  # adapte ton chemin
from Facturations.Devis.services.pdf_generator_service import generate_Facture_pdf
from Facturations.Factures.services.get_entreprise_complete import get_entreprise_complete  # ta fonction existante

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def download_facture_pdf(request, facture_id):
    """
    Télécharger le PDF d'une facture existante
    """
    try:
        # ✅ Récupérer la facture
        try:
            facture = FacturationFacture.objects.get(id=facture_id)
        except FacturationFacture.DoesNotExist:
            return Response({
                "success": False,
                "error": "Facture non trouvée"
            }, status=status.HTTP_404_NOT_FOUND)

        # ✅ Parser les JSON
        items = facture.items if isinstance(facture.items, list) else json.loads(facture.items or "[]")
        entreprise_data = {}
        try:
            if facture.entreprise:
                if isinstance(facture.entreprise, str):
                    try:
                        entreprise_json = json.loads(facture.entreprise)
                    except:
                        entreprise_json = {}
                elif isinstance(facture.entreprise, dict):
                    entreprise_json = facture.entreprise
                else:
                    entreprise_json = {}

                # Remplir avec les infos complètes si possible
                entreprise_id = entreprise_json.get("id") or getattr(facture.entreprise_0, "id", None)
                if entreprise_id:
                    entreprise_data = get_entreprise_complete(entreprise_id)
                else:
                    entreprise_data = entreprise_json
            elif facture.entreprise_0:
                entreprise_data = get_entreprise_complete(facture.entreprise_0.id)
        except Exception as e:
            print(f"⚠️ Erreur récupération entreprise pour PDF: {e}")
            entreprise_data = {}

        # ✅ Préparer les données pour le PDF
        facture_data = {
            "numero": facture.numero,
            "date": str(facture.date),
            "intitule": facture.intitule,
            "type": facture.type,
            "reglement": facture.reglement,
            "remise": float(facture.remise or 0),
            "sous_total_ht": float(facture.sous_total_ht or 0),
            "remise_global": float(facture.remise_global or 0),
            "montant_ht": float(facture.montant_ht),
            "montant_ttc": float(facture.montant_ttc),
            "logo": facture.logo,
            "theme": getattr(facture, 'theme', None) or 'standard',
            "primaryColor": getattr(facture, 'primary_color', None) or '#3b82f6',
            "showTVA": getattr(facture, 'show_tva', True) if getattr(facture, 'show_tva', True) is not None else True,
            "showIntitule": getattr(facture, 'show_intitule', True) if getattr(facture, 'show_intitule', True) is not None else True,
            "showDueDate": getattr(facture, 'show_due_date', True) if getattr(facture, 'show_due_date', True) is not None else True,
            "showEchance": getattr(facture, 'show_echance', True) if getattr(facture, 'show_echance', True) is not None else True,
            "currency": getattr(facture, 'devise', None) or 'MAD',
            "client": {
                "name": facture.client_name,
                "address": facture.client_address,
                "complement": facture.client_complement,
                "postalCode": facture.client_postalcode,
                "city": facture.client_city,
                "country": facture.client_country,
                "ice": facture.client_ice,
                "telephone": facture.client_telephone,
            },
            "items": items,
            "entreprise": entreprise_data
        }

        # ✅ Générer le PDF
        pdf_bytes = generate_Facture_pdf(facture_data)
        pdf_buffer = BytesIO(pdf_bytes)
        pdf_buffer.seek(0)

        # ✅ Retourner le PDF en téléchargement
        return FileResponse(
            pdf_buffer,
            as_attachment=True,
            filename=f"Facture_{facture.numero}.pdf",
            content_type="application/pdf"
        )

    except Exception as e:
        print(f"❌ Erreur lors du téléchargement du PDF: {str(e)}")
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
