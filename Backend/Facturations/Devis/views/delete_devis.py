from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework import status

from core.models.models_tables import Devis
from core.models.models_tables import GsReservationsStock ,GsStock


class DeleteDevisAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def delete(self, request, devis_id):
        try:
            # 1. Vérifier existence du devis
            try:
                devis = Devis.objects.get(id=devis_id)
            except Devis.DoesNotExist:
                return Response(
                    {"success": False, "error": "Devis non trouvé"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # 2. Récupérer les réservations associées

            reservations = GsReservationsStock.objects.filter(
                id_devis=devis.id, 
                statut_reservation="reserve"
            )

            nb_reservations = reservations.count()

            # 3. Annuler chaque réservation + ajuster le stock
            for reservation in reservations:
                stock = reservation.id_stock
                quantite = reservation.quantite_reservee

                # Annuler la réservation
                reservation.statut_reservation = "annule"
                reservation.save()

                # Diminuer le stock réservé
                stock.stock_reserve = max(stock.stock_reserve - quantite, 0)
                stock.save()

            # 4. Supprimer le devis
            devis.delete()

            message = "Devis supprimé avec succès"
            if nb_reservations > 0:
                message += f" et {nb_reservations} réservation(s) annulée(s)"

            return Response(
                {
                    "success": True,
                    "message": message,
                    "reservations_annulees": nb_reservations,
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response(
                {"success": False, "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
