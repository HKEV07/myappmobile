from django.db import transaction
from django.utils import timezone
from core.models.models_tables import GsReservationsStock, GsStock

def gerer_reservations_devis(devis_id, items, entreprise_id, user_id):
    """
    Gère les réservations de stock pour un devis
    - Annule les anciennes réservations
    - Crée les nouvelles selon les items
    """
    try:
        print(f"🎯 Gestion des réservations pour devis {devis_id}")

        with transaction.atomic():

            # 🔄 ANNULER LES ANCIENNES RÉSERVATIONS
            anciennes_reservations = (
                GsReservationsStock.objects
                .filter(id_devis=devis_id, statut_reservation="reserve")
                .select_related("id_stock")
            )

            if anciennes_reservations.exists():
                print(f"🔄 Annulation de {anciennes_reservations.count()} ancienne(s) réservation(s)")

            for r in anciennes_reservations:
                stock = r.id_stock
                quantite = r.quantite_reservee

                # Annuler la réservation
                r.statut_reservation = "annule"
                r.save()

                # Libérer le stock réservé
                stock.stock_reserve = (stock.stock_reserve or 0) - quantite
                stock.save(update_fields=["stock_reserve"])

            # 🔄 CRÉATION DES NOUVELLES RÉSERVATIONS
            produits_reserves = 0

            for item in items:
                if not item.get("id_stock"):
                    continue  # ce n'est pas un produit

                id_stock = item["id_stock"]
                quantite = float(item.get("quantity", 0))
                if quantite <= 0:
                    continue

                stock_obj = GsStock.objects.filter(id_stock=id_stock).first()
                if not stock_obj:
                    continue

                stock_disponible = (stock_obj.stock_actuel or 0) - (stock_obj.stock_reserve or 0)

                if stock_disponible >= quantite:
                    # Nouvelle réservation
                    GsReservationsStock.objects.create(
                        id_stock=stock_obj,
                        id_devis=devis_id,
                        quantite_reservee=quantite,
                        statut_reservation="reserve",
                        id_entreprise=entreprise_id,
                        created_by=user_id
                    )

                    # Mise à jour du stock réservé
                    stock_obj.stock_reserve = (stock_obj.stock_reserve or 0) + quantite
                    stock_obj.save(update_fields=["stock_reserve"])

                    produits_reserves += 1
                    print(f"   ✅ Réservation créée: {quantite} unités pour produit {id_stock}")

                else:
                    print(
                        f"   ⚠️ Stock insuffisant produit {id_stock}: dispo={stock_disponible}, demandé={quantite}"
                    )

        print(f"✅ Gestion réservations terminée: {produits_reserves} produit(s) réservé(s)")
        return True

    except Exception as e:
        print(f"❌ Erreur gestion réservations: {e}")
        return False
