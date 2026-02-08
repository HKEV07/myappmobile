from django.utils.timezone import now
from core.models.models_tables import (
    Devis,
    GsReservationsStock,
    GsStock,
    GsMouvementsStock
)
from django.db import transaction


def consommer_reservations_devis(devis_id, entreprise_id, user_id):
    """
    Consomme les réservations d’un devis (sortie de stock automatique)
    Version Django ORM – propre, sécurisée, transactionnelle
    """

    print(f"🎯 DÉBUT CONSOMMATION - Devis: {devis_id}, Entreprise: {entreprise_id}, User: {user_id}")

    try:
        with transaction.atomic():

            # Récupérer les réservations actives
            reservations = (
                GsReservationsStock.objects
                .select_related("id_stock")  # use the correct field name
                .filter(
                    id_devis=devis_id,
                    id_entreprise=entreprise_id,
                    statut_reservation="reserve"
                )
            )

            if not reservations.exists():
                print(f"ℹ️ Aucune réservation active pour le devis {devis_id}")
                return True

            print(f"📦 {reservations.count()} réservation(s) à consommer")

            # Infos devis
            devis_obj = Devis.objects.filter(id=devis_id).first()
            devis_numero = getattr(devis_obj, "numero", f"Devis-{devis_id}")
            client_name = getattr(devis_obj, "client_name", "")

            # Parcourir les réservations
            for res in reservations:
                stock = res.id_stock

                print(f"   • {stock.nom} ({stock.ref}): {res.quantite_reservee} unités")
                print(f"     Stock actuel: {stock.stock_actuel} | Stock réservé: {stock.stock_reserve}")

                # 1. Update réservation
                res.statut_reservation = "consomme"
                res.date_consommation = now()
                res.save()

                # 2. Mise à jour stock
                stock.stock_actuel = (stock.stock_actuel or 0) - res.quantite_reservee
                stock.stock_reserve = (stock.stock_reserve or 0) - res.quantite_reservee
                stock.date_modification = now()
                stock.save()

                # 3. Création mouvement stock
                prix_unitaire = stock.prix_vente_moyen or 0

                GsMouvementsStock.objects.create(
                    id_stock=stock,
                    type_mouvement="Sortie",
                    quantite=res.quantite_reservee,
                    prix_unitaire=prix_unitaire,
                    montant=res.quantite_reservee * prix_unitaire,
                    document=devis_numero,
                    origine="Automatique",
                    commentaire=devis_numero,
                    date_mouvement=now(),
                    client=client_name,
                    id_entreprise=entreprise_id,
                    created_by=user_id,
                    date_creation=now(),
                )

                print(f"     ✅ Stock mis à jour")
                print(f"     🔻 Stock actuel: {stock.stock_actuel}")
                print(f"     🔻 Stock réservé: {stock.stock_reserve}")

            print(f"✅ TOUTES les réservations du devis {devis_id} ont été consommées")
            return True

    except Exception as e:
        print(f"❌ ERREUR consommation réservations: {e}")
        import traceback
        traceback.print_exc()
        return False
