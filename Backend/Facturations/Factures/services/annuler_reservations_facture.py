from django.db import transaction
from core.models.models_tables import GsReservationsStock


def annuler_reservations_facture(facture_id, entreprise_id):
    """
    Annule toutes les réservations de stock d'une facture.
    Retourne le nombre de réservations annulées.
    """
    try:
        if not facture_id or not entreprise_id:
            return 0

        # Récupérer les réservations actives
        reservations = GsReservationsStock.objects.filter(
            id_facture=facture_id,
            id_entreprise=entreprise_id,
            statut_reservation='reserve'
        ).select_related('id_stock')

        if not reservations.exists():
            print(f"ℹ️ Aucune réservation active pour la facture {facture_id}")
            return 0

        print(f"📦 {reservations.count()} réservation(s) à annuler pour la facture {facture_id}")

        with transaction.atomic():
            for res in reservations:
                stock = res.id_stock
                quantite = float(res.quantite_reservee or 0)
                stock_reserve = float(stock.stock_reserve or 0) if stock else 0

                # Annuler la réservation
                res.statut_reservation = 'annule'
                res.save(update_fields=['statut_reservation'])

                # Mettre à jour le stock réservé
                if stock:
                    stock.stock_reserve = max(stock_reserve - quantite, 0)
                    stock.save(update_fields=['stock_reserve'])

                print(f"   ✅ Réservation {res.id_reservation} annulée: {quantite} unités libérées")

        print(f"✅ Toutes les réservations de la facture {facture_id} ont été annulées")
        return reservations.count()

    except Exception as e:
        print(f"❌ ERREUR annulation réservations facture: {e}")
        import traceback
        traceback.print_exc()
        return 0
