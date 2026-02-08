from rest_framework.views import APIView
from rest_framework.response import Response
from django.http import HttpResponse
from core.models.models_tables import Devis, Entreprises
from io import BytesIO
import json
from Facturations.Devis.services.pdf_generator_service import generate_devis_pdf

class DownloadDevisPDFAPIView(APIView):
    """
    Génère et renvoie le PDF du devis en téléchargement.
    """

    def get(self, request, devis_id):
        entreprise_id = request.query_params.get('entreprise_id') or request.headers.get('Entreprise-ID')
        if not entreprise_id:
            return Response({"success": False, "error": "Entreprise ID requis"}, status=400)

        try:
            devis_id_int = int(devis_id)
            entreprise_id_int = int(entreprise_id)
        except ValueError:
            return Response({"success": False, "error": "ID devis ou entreprise invalide"}, status=400)

        try:
            # 🔹 Correction ici : utiliser entreprise_0_id et select_related('entreprise_0')
            devis = Devis.objects.filter(id=devis_id_int, entreprise_0_id=entreprise_id_int)\
                                 .select_related('entreprise_0').first()

            if not devis:
                return Response({"success": False, "error": "Devis non trouvé pour cette entreprise"}, status=404)

            # Gestion items
            items_data = devis.items or []
            if isinstance(items_data, str):
                try:
                    items_data = json.loads(items_data)
                except:
                    items_data = []
            if not isinstance(items_data, list):
                items_data = [items_data] if isinstance(items_data, dict) else []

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
                'workspace': getattr(entreprise, 'workspace', "") if entreprise else ""
            }

            devis_complet = {
                'numero': devis.numero,
                'date': devis.date.strftime('%Y-%m-%d') if hasattr(devis.date, 'strftime') else devis.date,
                'montant_ht': float(devis.montant_ht or 0.0),
                'montant_ttc': float(devis.montant_ttc or 0.0),
                'intitule': devis.intitule or "",
                'type': devis.type or "devis",
                'reglement': devis.reglement or "30 jours",
                'remise': float(devis.remise or 0.0),
                'sous_total_ht': float(devis.sous_total_ht or 0.0),
                'remise_global': float(devis.remise_global or 0.0),
                'logo': devis.logo,
                'theme': getattr(devis, 'theme', None) or 'standard',
                'primaryColor': getattr(devis, 'primary_color', None) or '#3b82f6',
                'showTVA': getattr(devis, 'show_tva', True) if getattr(devis, 'show_tva', True) is not None else True,
                'showIntitule': getattr(devis, 'show_intitule', True) if getattr(devis, 'show_intitule', True) is not None else True,
                'showDueDate': getattr(devis, 'show_due_date', True) if getattr(devis, 'show_due_date', True) is not None else True,
                'showEchance': getattr(devis, 'show_echance', True) if getattr(devis, 'show_echance', True) is not None else True,
                'currency': getattr(devis, 'devise', None) or 'MAD',
                'items': items_data,
                'client': {
                    'name': devis.client_name,
                    'address': devis.client_address,
                    'complement': devis.client_complement,
                    'postalCode': devis.client_postalcode,
                    'city': devis.client_city,
                    'country': devis.client_country,
                    'ice': devis.client_ice,
                    'telephone': devis.client_telephone
                },
                'entreprise': entreprise_info
            }

            pdf_bytes = generate_devis_pdf(devis_complet)
            response = HttpResponse(pdf_bytes, content_type='application/pdf')
            filename = f"Devis_{devis_complet.get('numero', devis_id_int)}.pdf"
            response['Content-Disposition'] = f'attachment; filename={filename}'
            return response

        except Exception as e:
            import traceback
            print(traceback.format_exc())
            return Response({"success": False, "error": str(e)}, status=500)
