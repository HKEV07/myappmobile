from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework import status
from django.utils.timezone import now

from core.models.models_tables import Devis
from ..serializers import UpdateDevisStatutSerializer

from Facturations.Devis.services.consommer_reservations_devis import consommer_reservations_devis
from Facturations.Devis.services.creer_mouvements_stock_facture import creer_mouvements_stock_facture

from rest_framework.parsers import JSONParser

class UpdateDevisStatutAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    def put(self, request, devis_id):
        serializer = UpdateDevisStatutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        nouveau_statut = serializer.validated_data["statut"]

        statuts_valides = [
            "Brouillon", "Envoyé", "Partiellement payé",
            "Payé", "Facturé", "Annulé"
        ]

        if nouveau_statut not in statuts_valides:
            return Response(
                {"success": False,
                 "error": f"Statut invalide. Valeurs acceptées: {', '.join(statuts_valides)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            devis = Devis.objects.get(id=devis_id)
        except Devis.DoesNotExist:
            return Response(
                {"success": False, "error": "Devis non trouvé"},
                status=status.HTTP_404_NOT_FOUND
            )

        ancien_statut = devis.statut
        entreprise_id = devis.entreprise_0_id  
        user_id = request.user.id


        # Déclencheurs
        statuts_consommation = ["Partiellement payé", "Payé", "Facturé"]

        doit_consommer = (
            nouveau_statut in statuts_consommation and
            ancien_statut not in statuts_consommation
        )

        doit_creer_mouvements = (
            nouveau_statut == "Facturé" and
            ancien_statut != "Facturé"
        )

        # 🔥 Consommer réservations
        if doit_consommer:
            success = consommer_reservations_devis(
                devis.id, entreprise_id, user_id
            )
            if not success:
                return Response(
                    {"success": False, "error": "Erreur lors de la consommation du stock"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        # 📦 Créer mouvements de stock
        if doit_creer_mouvements:
            try:
                creer_mouvements_stock_facture(
                    devis.id, entreprise_id, user_id
                )
            except Exception:
                # On ne bloque pas le statut mais on log
                print("⚠️ Erreur création mouvements stock")

        # 🔄 Mise à jour du statut
        devis.statut = nouveau_statut
        devis.date_modification = now()
        devis.save()

        message = f"Statut mis à jour: {ancien_statut} → {nouveau_statut}"
        if doit_consommer:
            message += " (stock consommé)"
        if doit_creer_mouvements:
            message += " (mouvements stock créés)"

        return Response(
            {
                "success": True,
                "message": message,
                "ancien_statut": ancien_statut,
                "nouveau_statut": nouveau_statut,
                "stock_consomme": doit_consommer,
                "mouvements_stock_crees": doit_creer_mouvements,
            },
            status=status.HTTP_200_OK
        )
