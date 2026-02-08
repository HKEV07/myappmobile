from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
import json
from io import BytesIO

from core.models.models_tables import FacturationFacture, Users  # adapte le chemin
from Facturations.Devis.services.pdf_generator_service import generate_Facture_pdf  # ta fonction de génération PDF
from utils.azure_storage import storage_file  # ta fonction de stockage Azure

@api_view(["PUT"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def update_facture(request, facture_id):
    """
    Mettre à jour une facture
    """
    try:
        data = request.data

        # ✅ Vérifier si la facture existe
        try:
            facture = FacturationFacture.objects.get(id=facture_id)
        except FacturationFacture.DoesNotExist:
            return Response({
                "success": False,
                "error": "Facture non trouvée"
            }, status=status.HTTP_404_NOT_FOUND)

        # ✅ Afficher les infos de l'utilisateur pour debug
        user_id = data.get('created_by')  # correspond à Users.id
        user_email = data.get('user_email')
        user_denomination = data.get('user_denomination')
        print(f"📝 Modification de la facture {facture_id} par {user_email} (ID {user_id}, {user_denomination})")

        # ✅ Mise à jour des champs
        facture.numero = data.get('numero', facture.numero)
        facture.client_name = data.get('client_name', facture.client_name)
        facture.client_address = data.get('client_address', facture.client_address)
        facture.client_complement = data.get('client_complement', facture.client_complement)
        facture.client_postalcode = data.get('client_postalcode', facture.client_postalcode)
        facture.client_city = data.get('client_city', facture.client_city)
        facture.client_country = data.get('client_country', facture.client_country)
        facture.client_ice = data.get('client_ice', facture.client_ice)
        facture.client_telephone = data.get('client_telephone', facture.client_telephone)
        facture.date = data.get('date', facture.date)
        facture.intitule = data.get('intitule', facture.intitule)
        facture.type = data.get('type', facture.type)
        facture.reglement = data.get('reglement', facture.reglement)
        facture.remise = data.get('remise', facture.remise)
        facture.sous_total_ht = data.get('sous_total_ht', facture.sous_total_ht)
        facture.remise_global = data.get('remise_global', facture.remise_global)
        facture.montant_ht = data.get('montant_ht', facture.montant_ht)
        facture.montant_ttc = data.get('montant_ttc', facture.montant_ttc)
        facture.statut = data.get('statut', facture.statut)
        facture.items = data.get('items', facture.items)
        facture.entreprise = data.get('entreprise', facture.entreprise)
        facture.logo = data.get('logo', facture.logo)
        facture.date_modification = timezone.now()

        facture.save()

        print(f"✅ Facture {facture_id} mise à jour avec succès.")

        # ✅ Régénération du PDF si nécessaire
        try:
            facture_data = {
                'numero': facture.numero,
                'date': str(facture.date),
                'intitule': facture.intitule or '',
                'type': facture.type or 'Facture',
                'reglement': facture.reglement or '30 jours',
                'remise': float(facture.remise or 0),
                'sous_total_ht': float(facture.sous_total_ht or 0),
                'remise_global': float(facture.remise_global or 0),
                'montant_ht': float(facture.montant_ht),
                'montant_ttc': float(facture.montant_ttc),
                'logo': facture.logo,
                'theme': data.get('theme', 'standard'),
                'primaryColor': data.get('primaryColor', '#3b82f6'),
                'showTVA': data.get('showTVA', True),
                'currency': 'MAD',
                'client': {
                    'name': facture.client_name,
                    'address': facture.client_address,
                    'complement': facture.client_complement,
                    'postalCode': facture.client_postalcode,
                    'city': facture.client_city,
                    'country': facture.client_country or 'Maroc',
                    'ice': facture.client_ice,
                    'telephone': facture.client_telephone
                },
                'items': facture.items or [],
                'entreprise': facture.entreprise or {}
            }

            pdf_bytes = generate_Facture_pdf(facture_data)
            pdf_file = BytesIO(pdf_bytes)
            pdf_file.name = f"Facture_{facture.numero}_modifiee.pdf"
            
            pdf_file.seek(0)
            filename = f"Facture_{facture.numero.replace('/', '_')}_modifiee.pdf"
            id_doc = storage_file(filename, pdf_file, "ventes", user_denomination, user_id)

            # id_doc = storage_file(pdf_file, "ventes", user_denomination, user_id)
            print(f"✅ PDF mis à jour avec ID {id_doc}")

        except Exception as pdf_error:
            print(f"⚠️ Erreur lors de la régénération du PDF: {pdf_error}")

        return Response({
            "success": True,
            "message": "Facture modifiée avec succès"
        }, status=status.HTTP_200_OK)

    except Exception as e:
        print(f"❌ Erreur lors de la modification de la facture: {e}")
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
