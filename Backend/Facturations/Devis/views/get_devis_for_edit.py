from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
import json

from core.models.models_tables import Devis
from Entreprises.models import Entreprises


class GetDevisForEditAPIView(APIView):

    def get(self, request, devis_id):

        # Vérifier entreprise_id dans les paramètres
        entreprise_id = request.query_params.get("entreprise_id")
        if not entreprise_id:
            return Response(
                {"success": False, "error": "Le paramètre entreprise_id est requis"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            entreprise_id = int(entreprise_id)
        except ValueError:
            return Response(
                {"success": False, "error": "entreprise_id doit être un entier"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # 🔎 Récupérer le devis avec la vraie relation ForeignKey
            devis = (
                Devis.objects
                .select_related("entreprise_0")
                .filter(id=devis_id, entreprise_0_id=entreprise_id)
                .first()
            )

            if not devis:
                return Response(
                    {"success": False, "error": "Devis introuvable pour cette entreprise"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # -----------------------
            # 🔄 Gestion des items JSON
            # -----------------------
            try:
                items = json.loads(devis.items) if isinstance(devis.items, str) else (devis.items or [])
            except:
                items = []

            # Normaliser les items
            items_complets = []
            for i, item in enumerate(items):
                if isinstance(item, dict):
                    items_complets.append({
                        "id": item.get("id", i + 1),
                        "designation": item.get("designation", ""),
                        "quantity": float(item.get("quantity", 1)),
                        "unit": item.get("unit", "pcs"),
                        "unitPrice": float(item.get("unitPrice", 0)),
                        "tva": float(item.get("tva", 20)),
                        "amountHT": float(item.get("amountHT", 0)),                        "description": str(item.get("description", ""))                    })
            if not items_complets:
                items_complets = [{"id": 1, "designation": "", "quantity": 1, "unit": "pcs", "unitPrice": 0, "tva": 20, "amountHT": 0}]

            # -----------------------
            # 🏢 Informations entreprise
            # -----------------------
            e = devis.entreprise_0  # <-- utiliser la ForeignKey
            entreprise_info = {
                "nom": e.nom if e else "",
                "adresse": e.adresse if e else "",
                "telephone": e.telephone if e else "",
                "email": e.email if e else "",
                "rib": e.rib if e else "",
                "ice": e.ice if e else "",
                "rc": e.rc if e else "",
                "tp": e.tp if e else "",
                "code_swift": e.code_swift if e else "",
                "id_fiscale": e.id_fiscale if e else "",
                "workspace": e.workspace if e else "",
            }

            # -----------------------
            # 📦 Construction réponse finale
            # -----------------------
            devis_complet = {
                "id": str(devis.id),
                "numero": devis.numero or "",
                "client_name": devis.client_name or "",
                "client_address": devis.client_address or "",
                "client_complement": devis.client_complement or "",
                "client_postalcode": devis.client_postalcode or "",
                "client_city": devis.client_city or "",
                "client_country": devis.client_country or "France",
                "client_ice": devis.client_ice or "",
                "client_telephone": devis.client_telephone or "",
                "date": devis.date.strftime("%Y-%m-%d") if devis.date else timezone.now().strftime("%Y-%m-%d"),
                "montant_ht": float(devis.montant_ht or 0),
                "montant_ttc": float(devis.montant_ttc or 0),
                "statut": devis.statut or "Brouillon",
                "items": items_complets,
                "intitule": devis.intitule or "",
                "type": devis.type or "devis",
                "reglement": devis.reglement or "30 jours",
                "remise": float(devis.remise or 0),
                "sous_total_ht": float(devis.sous_total_ht or 0),
                "remise_global": float(devis.remise_global or 0),
                "entreprise_id": devis.entreprise_0_id,
                "logo": devis.logo if devis.logo else None,
                "encaisse": float(getattr(devis, "encaisse", 0) or 0),
                "entreprise": entreprise_info,
                # Template customization
                "template_id": devis.template_id,
                "theme": devis.theme or "standard",
                "primary_color": devis.primary_color or "#3b82f6",
                "show_tva": devis.show_tva if devis.show_tva is not None else True,
                "show_intitule": devis.show_intitule if devis.show_intitule is not None else True,
                "show_due_date": devis.show_due_date if devis.show_due_date is not None else True,
                "show_echance": devis.show_echance if devis.show_echance is not None else True,
            }

            return Response(
                {"success": True, "devis": devis_complet, "message": "Devis chargé avec succès"},
                status=status.HTTP_200_OK
            )

        except Exception as e:
            # Toujours renvoyer un JSON même en cas d'erreur
            import traceback
            print(traceback.format_exc())
            return Response({"success": False, "error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
