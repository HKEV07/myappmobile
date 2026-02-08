from django.utils import timezone
from core.models.models_tables import GsReservationsStock, GsStock

def annuler_reservations_devis(devis_id, entreprise_id):
    """
    Annule toutes les réservations de stock liées à un devis
    """
    try:
        print(f"🗑️ Annulation des réservations pour devis {devis_id}")

        # Récupérer les réservations actives
        reservations = GsReservationsStock.objects.filter(
            id_devis=devis_id,
            id_entreprise=entreprise_id,
            statut_reservation="reserve"
        ).select_related("id_stock")

        if not reservations.exists():
            print(f"ℹ️ Aucune réservation active pour le devis {devis_id}")
            return 0

        print(f"📦 {reservations.count()} réservation(s) à annuler")
        total_annulees = 0

        for reservation in reservations:
            stock_obj = reservation.id_stock
            quantite = reservation.quantite_reservee

            # Annuler la réservation
            reservation.statut_reservation = "annule"
            reservation.save()

            # Mise à jour du stock réservé
            stock_obj.stock_reserve = (stock_obj.stock_reserve or 0) - quantite
            stock_obj.save(update_fields=["stock_reserve"])

            print(f"   ✅ Réservation {reservation.id_reservation} annulée: {quantite} unités libérées")
            total_annulees += 1

        print(f"✅ Toutes les réservations du devis {devis_id} ont été annulées")
        return total_annulees

    except Exception as e:
        print(f"❌ ERREUR annulation réservations: {e}")
        return 0
