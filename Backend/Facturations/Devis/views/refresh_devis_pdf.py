"""
⭐ Endpoint pour rafraîchir le PDF du devis
Régénère le PDF à partir des données actuelles en base
Stocke en Azure et sauvegarde l'URL dans la BDD
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from django.utils.decorators import method_decorator
from django.conf import settings

from core.models.models_tables import Devis, Entreprises
from Facturations.Devis.services.pdf_generator_service import generate_devis_pdf
from io import BytesIO
import json
from azure.storage.blob import BlobServiceClient, ContentSettings
import os


@method_decorator(csrf_protect, name='post')
class RefreshDevisPDFAPIView(APIView):
    """
    POST /Facturations/Devis/{devis_id}/refresh-pdf/
    
    Régénère le PDF du devis avec les données actuelles
    Stocke en Azure et sauvegarde l'URL dans devis.pdf_url
    """
    
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, devis_id):
        entreprise_id = request.query_params.get('entreprise_id') or request.headers.get('Entreprise-ID')
        if not entreprise_id:
            return Response(
                {"success": False, "error": "Entreprise ID requis"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            devis_id_int = int(devis_id)
            entreprise_id_int = int(entreprise_id)
        except ValueError:
            return Response(
                {"success": False, "error": "ID devis ou entreprise invalide"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # 1️⃣ Récupérer le devis actuel depuis la base
            devis = Devis.objects.filter(
                id=devis_id_int,
                entreprise_0_id=entreprise_id_int
            ).select_related('entreprise_0').first()

            if not devis:
                return Response(
                    {"success": False, "error": "Devis non trouvé"},
                    status=status.HTTP_404_NOT_FOUND
                )

            print(f"✅ Devis trouvé: {devis.numero}")

            # 2️⃣ Construire les données du PDF depuis la BDD
            items_data = devis.items or []
            if isinstance(items_data, str):
                try:
                    items_data = json.loads(items_data)
                except:
                    items_data = []
            if not isinstance(items_data, list):
                items_data = [items_data] if isinstance(items_data, dict) else []

            print(f"✅ Items parsés: {len(items_data)} items")

            # Debug: afficher chaque item et sa description
            for idx, it in enumerate(items_data):
                try:
                    desc = it.get('description') if isinstance(it, dict) else None
                except Exception:
                    desc = None
                print(f"[REFRESH DEBUG] item[{idx}] designation={it.get('designation') if isinstance(it, dict) else 'N/A'} id={it.get('id') if isinstance(it, dict) else 'N/A'} description={repr(desc)}")

            # Infos entreprise
            entreprise = devis.entreprise_0
            entreprise_info = {
                'nom': entreprise.nom if entreprise else "Votre entreprise",
                'adresse': entreprise.adresse if entreprise else "",
                'telephone': entreprise.telephone if entreprise else "",
                'email': entreprise.email if entreprise else "",
                'rib': entreprise.rib if entreprise else "",
                'ice': entreprise.ice if entreprise else "",
                'rc': entreprise.rc if entreprise else "",
                'tp': entreprise.tp if entreprise else "",
                'code_swift': entreprise.code_swift if entreprise else "",
                'id_fiscale': entreprise.id_fiscale if entreprise else "",
                'logo': getattr(entreprise, 'logo', None) if entreprise else None,
                'workspace': getattr(entreprise, 'workspace', "") if entreprise else ""
            }

            # Infos client
            client_info = {
                'name': devis.client_name or "Client",
                'address': devis.client_address or "",
                'complement': devis.client_complement or "",
                'postalCode': devis.client_postalcode or "",
                'city': devis.client_city or "",
                'country': devis.client_country or "",
                'ice': devis.client_ice or "",
                'telephone': devis.client_telephone or "",
            }

            # 3️⃣ Construire le payload pour le générateur
            pdf_data = {
                "numero": devis.numero or "SansNum",
                "date": devis.date.strftime('%Y-%m-%d') if hasattr(devis.date, 'strftime') else (devis.date.isoformat() if devis.date else ""),
                "intitule": devis.intitule or "",
                "type": "devis",
                "reglement": devis.reglement or "30 jours",
                "remise": float(devis.remise or 0),
                "sous_total_ht": float(devis.sous_total_ht or 0),
                "remise_global": float(devis.remise_global or 0),
                "montant_ht": float(devis.montant_ht or 0),
                "montant_ttc": float(devis.montant_ttc or 0),
                "logo": devis.logo,
                "theme": getattr(devis, 'theme', None) or "standard",
                "primaryColor": getattr(devis, 'primary_color', None) or "#3b82f6",
                "showTVA": getattr(devis, 'show_tva', True) if getattr(devis, 'show_tva', True) is not None else True,
                "showIntitule": getattr(devis, 'show_intitule', True) if getattr(devis, 'show_intitule', True) is not None else True,
                "showDueDate": getattr(devis, 'show_due_date', True) if getattr(devis, 'show_due_date', True) is not None else True,
                "showEchance": getattr(devis, 'show_echance', True) if getattr(devis, 'show_echance', True) is not None else True,
                "currency": getattr(devis, 'devise', None) or "MAD",
                "showWatermark": True,
                "watermarkOpacity": 0.05,
                "watermarkSize": 40,
                "watermarkGrayscale": False,
                "client": client_info,
                "items": items_data,
                "entreprise": entreprise_info
            }

            # 4️⃣ Générer le PDF
            print(f"🔄 Génération du PDF...")
            pdf_bytes = generate_devis_pdf(pdf_data)
            print(f"✅ PDF généré: {len(pdf_bytes)} bytes")

            # 5️⃣ Stocker en Azure
            pdf_url = None
            safe_filename = f"Devis_{str(devis.numero).replace('/', '_')}.pdf"
            
            try:
                # Configuration Azure depuis Django settings
                CONTAINER_URL = getattr(settings, 'CONTAINER_URL', None)
                CONNECTION_STRING = getattr(settings, 'CONNECTION_STRING', None)
                
                if CONTAINER_URL and CONNECTION_STRING:
                    try:
                        user_name = getattr(request.user, "username", "utilisateur")
                        
                        # Construire le blob_name
                        blob_name = f"{user_name}/devis/{safe_filename}"
                        
                        # Initialiser Azure
                        blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
                        container_name = CONTAINER_URL.split("/")[-1]
                        container_client = blob_service_client.get_container_client(container_name)
                        
                        # Uploader le PDF
                        blob_client = container_client.get_blob_client(blob_name)
                        blob_client.upload_blob(
                            pdf_bytes,
                            overwrite=True,
                            content_settings=ContentSettings(
                                content_type="application/pdf",
                                content_disposition="inline"
                            )
                        )
                        
                        # Construire l'URL
                        pdf_url = f"{CONTAINER_URL}/{blob_name}"
                        print(f"✅ PDF uploadé: {pdf_url}")
                        
                        # 6️⃣ Sauvegarder l'URL dans la BDD
                        devis.pdf_url = pdf_url
                        devis.save(update_fields=['pdf_url'])
                        print(f"✅ URL PDF sauvegardée en BDD pour devis {devis.numero}")
                    except Exception as azure_err:
                        print(f"⚠️ Erreur Azure: {azure_err}")
                        import traceback
                        traceback.print_exc()
                        # ⚠️ NE PAS ÉCHOUER - continuer sans Azure
                        pdf_url = f"blob://{safe_filename}"
                else:
                    print("⚠️ Configuration Azure manquante - sauvegarde sans blob")
                    pdf_url = f"blob://{safe_filename}"

            except Exception as e:
                print(f"⚠️ Erreur lors du stockage: {e}")
                import traceback
                traceback.print_exc()
                pdf_url = f"blob://{safe_filename}"

            # 7️⃣ Répondre avec succès
            print(f"✅ Réponse: success=True, pdf_url={pdf_url}")
            return Response({
                "success": True,
                "pdf_url": pdf_url,
                "message": f"PDF du devis {devis.numero} régénéré avec succès"
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(f"❌ Erreur refresh PDF: {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {"success": False, "error": f"Erreur: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
