from Facturations.Devis.services.pdf_generator_service import generate_devis_pdf
from utils.azure_storage import storage_file
from io import BytesIO
temp_storage = {}


def generer_et_stocker_pdf_devis(devis_id, devis_data, user_id, user_denomination):
    """
    Génère le PDF du devis et le stocke automatiquement sur Azure
    Retourne (pdf_url, id_doc) ou (None, None) en cas d'erreur
    """
    try:
        print(f"📄 Génération et stockage PDF pour devis {devis_id}")
        
        # Préparer les données pour le PDF
        pdf_data = {
            'numero': devis_data.get('numero', ''),
            'date': devis_data.get('date', ''),
            'intitule': devis_data.get('intitule', ''),
            'type': devis_data.get('type', 'devis'),
            'reglement': devis_data.get('reglement', '30 jours'),
            'remise': float(devis_data.get('remise', 0)),
            'sous_total_ht': float(devis_data.get('sous_total_ht', 0)),
            'remise_global': float(devis_data.get('remise_global', 0)),
            'montant_ht': float(devis_data.get('montant_ht', 0)),
            'montant_ttc': float(devis_data.get('montant_ttc', 0)),
            'logo': devis_data.get('logo'),
            'theme': 'standard',
            'primaryColor': '#3b82f6',
            'showTVA': True,
            'currency': devis_data.get('devise', 'MAD'),
            'showWatermark': True,
            'watermarkOpacity': 0.05,
            'watermarkSize': 40,
            'watermarkGrayscale': False,
            'client': {
                'name': devis_data.get('client_name', ''),
                'address': devis_data.get('client_address', ''),
                'complement': devis_data.get('client_complement', ''),
                'postalCode': devis_data.get('client_postalcode', ''),
                'city': devis_data.get('client_city', ''),
                'country': devis_data.get('client_country', 'Maroc'),
                'ice': devis_data.get('client_ice', ''),
                'telephone': devis_data.get('client_telephone', '')
            },
            'items': devis_data.get('items', []),
            'entreprise': devis_data.get('entreprise', {})
        }
        
        # Générer le PDF
        pdf_bytes = generate_devis_pdf(pdf_data)
        print(f"✅ PDF généré: {len(pdf_bytes)} bytes")
        
        # Stocker sur Azure
        pdf_file = BytesIO(pdf_bytes)
        pdf_file.name = f"Devis_{pdf_data['numero'].replace('/', '_')}.pdf"
        pdf_file.seek(0)
        
        operation = "devis"
        
        id_doc = storage_file(
            pdf_file.name,
            pdf_file,
            operation,
            user_denomination,
            user_id
        )
        
        if isinstance(id_doc, tuple):
            print(f"⚠️ Erreur stockage Azure")
            return None, None
        
        # Récupérer l'URL
        pdf_url = temp_storage.get("last_blob_url", "")
        
        print(f"✅ PDF stocké sur Azure - ID: {id_doc}, URL: {pdf_url}")
        return pdf_url, id_doc
        
    except Exception as e:
        print(f"❌ Erreur génération/stockage PDF: {e}")
        import traceback
        traceback.print_exc()
        return None, None
