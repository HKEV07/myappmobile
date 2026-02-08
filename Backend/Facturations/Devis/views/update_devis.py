from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from django.db import transaction
import json

from core.models.models_tables import Devis
from Entreprises.models import Entreprises

# Importer ta fonction si elle existe dans ton projet
# from core.services.reservations import gerer_reservations_devis
from Facturations.Devis.services.gerer_reservations_devis import gerer_reservations_devis


class UpdateDevisAPIView(APIView):

    def put(self, request, devis_id):
        data = request.data

        # -------------------------
        # 1) Vérification données
        #-------------------------
        if not data:
            return Response(
                {"success": False, "error": "Aucune donnée fournie"},
                status=status.HTTP_400_BAD_REQUEST
            )

        required = ["numero", "client_name", "date", "montant_ht", "montant_ttc", "entreprise_id"]
        for field in required:
            if field not in data:
                return Response(
                    {"success": False, "error": f"Champ manquant: {field}"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # -------------------------
        # 2) Vérifier existence devis
        #-------------------------
        devis = Devis.objects.filter(id=devis_id).first()
        if not devis:
            return Response(
                {"success": False, "error": "Devis non trouvé"},
                status=status.HTTP_404_NOT_FOUND
            )

        # -------------------------
        # 3) Normalisation items JSON
        #-------------------------
        items = data.get("items", [])
        # Si le frontend envoie une chaîne JSON, la parser
        if isinstance(items, str):
            try:
                items = json.loads(items)
            except Exception:
                items = []

        # Assurer que chaque item contient un champ description (chaîne)
        for it in items:
            if isinstance(it, dict):
                it["description"] = str(it.get("description", "")) if it.get("description", None) is not None else ""

        # Stocker directement la structure (JSONField gère la sérialisation)
        # items_json = json.dumps(items, ensure_ascii=False)

        # -------------------------
        # 4) Correction logo
        #-------------------------
        logo_data = data.get("logo")
        if logo_data == "":
            logo_data = None

        # -------------------------
        # 5) Update ORM sécurisé
        #-------------------------
        try:
            with transaction.atomic():

                devis.numero = data["numero"]
                devis.client_name = data["client_name"]
                devis.client_address = data.get("client_address", "")
                devis.client_complement = data.get("client_complement", "")
                devis.client_postalcode = data.get("client_postalcode", "")
                devis.client_city = data.get("client_city", "")
                devis.client_country = data.get("client_country", "")
                devis.client_ice = data.get("client_ice", "")
                devis.client_telephone = data.get("client_telephone", "")
                devis.date = data["date"]
                devis.intitule = data.get("intitule", "")
                devis.type = data.get("type", "devis")
                devis.reglement = data.get("reglement", "30 jours")
                devis.remise = float(data.get("remise", 0))
                devis.sous_total_ht = float(data.get("sous_total_ht", 0))
                devis.remise_global = float(data.get("remise_global", 0))
                devis.montant_ht = float(data["montant_ht"])
                devis.montant_ttc = float(data["montant_ttc"])
                
                # 🔑 IMPORTANT: Capturer l'ancien statut pour déclencher le signal
                old_statut = devis.statut
                devis.statut = data.get("statut", "Brouillon")
                
                devis.items = items
                devis.entreprise_id = int(data["entreprise_id"])
                devis.encaisse = float(data.get("encaisse", 0))
                devis.logo = logo_data
                devis.date_modification = timezone.now()

                devis.save()
                
                # 📝 LOG: Changement de statut
                if old_statut != devis.statut:
                    print(f"\n📊 Changement de statut devis #{devis.numero}")
                    print(f"   {old_statut} → {devis.statut}")
                    print(f"   Signal: create_mandate_on_devis_validation va être déclenché...")

                # Debug: afficher items sauvegardés (pour vérifier la description)
                try:
                    print(f"[UPDATE DEBUG] devis.id={devis.id} items_saved={devis.items}")
                except Exception as dbg_e:
                    print(f"[UPDATE DEBUG] Erreur debug print: {dbg_e}")

                # ---------------------------------------------------------
                # 6) Appel fonction réservations (comme dans ton Flask)
                # ---------------------------------------------------------
                user_id = data.get('created_by', 1)

                succes_resa = gerer_reservations_devis(
                    devis.id,
                    items,
                    devis.entreprise_id,
                    user_id
                )

                if not succes_resa:
                    print("⚠️ Problème lors de la mise à jour des réservations")

        except Exception as e:
            return Response(
                {"success": False, "error": f"Erreur interne: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # -------------------------
        # 7) Réponse OK
        #-------------------------
        return Response(
            {"success": True, "message": "Devis mis à jour avec succès"},
            status=status.HTTP_200_OK
        )
