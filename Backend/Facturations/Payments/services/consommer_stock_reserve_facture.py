from django.db import transaction
from django.utils.timezone import now
from django.db.models import Sum

from core.models.models_tables import (
    FacturationFacture,
    PaiementsEffectuesFacture,
    GsReservationsStock,
    GsStock,
    GsMouvementsStock
)


def consommer_stock_reserve_facture(facture_numero: str, montant_paye=None):
    """
    Consomme le stock réservé d'une facture lorsque son paiement total est atteint.
    Version Django ORM.
    """
    try:
        print(f"🔄 Vérification consommation stock pour facture {facture_numero}")

        # 1. Charger la facture
        facture = FacturationFacture.objects.filter(numero=facture_numero).first()
        if not facture:
            print(f"❌ Facture {facture_numero} non trouvée")
            return False

        facture_id = facture.id
        entreprise_id = facture.entreprise_0_id
        montant_total = float(facture.montant_ttc)

        # 2. Total déjà payé
        total_paye = (
            PaiementsEffectuesFacture.objects
            .filter(facture_numero=facture_numero)
            .aggregate(total=Sum("montant"))
            .get("total") or 0
        )
        total_paye = float(total_paye)

        # 3. Si facture entièrement payée → consommer les réservations
        if total_paye >= montant_total:
            print(f"✅ Facture {facture_numero} complètement payée ({total_paye}/{montant_total})")

            # Récupérer les réservations actives
            reservations = (
                GsReservationsStock.objects
                .select_related("id_stock")
                .filter(
                    id_facture=facture_id,
                    id_entreprise=entreprise_id,
                    statut_reservation="reserve"
                )
            )

            if not reservations.exists():
                print(f"ℹ️ Aucune réservation à consommer pour la facture {facture_numero}")
                return True

            print(f"📦 {reservations.count()} réservation(s) à consommer")

            # Atomic transaction
            with transaction.atomic():
                for res in reservations:
                    stock = res.id_stock
                    quantite = float(res.quantite_reservee or 0)

                    print(f"🔧 Traitement réservation {res.id_reservation}: {stock.nom} - {quantite} unités")

                    # a) Mettre à jour réservation
                    res.statut_reservation = "consomme"
                    res.date_consommation = now()
                    res.save()

                    # b) Mettre à jour stock
                    ancien_stock = stock.stock_actuel or 0
                    ancien_reserve = stock.stock_reserve or 0

                    stock.stock_actuel = ancien_stock - quantite
                    stock.stock_reserve = ancien_reserve - quantite
                    stock.save()

                    # c) Créer mouvement sortie auto
                    mouvement = GsMouvementsStock.objects.create(
                        id_stock=stock,
                        type_mouvement="Sortie",
                        quantite=quantite,
                        prix_unitaire=stock.prix_vente_moyen or 0,
                        montant=quantite * float(stock.prix_vente_moyen or 0),
                        document=facture_numero,
                        origine="Automatique",
                        commentaire=f"Consommation automatique - Paiement facture {facture_numero}",
                        date_mouvement=now(),
                        client=facture.client_name or "",
                        id_entreprise=entreprise_id,
                        created_by=None,
                    )

                    print(f"✅ Stock consommé: {stock.nom} ({stock.ref}) - {quantite} unités")
                    print(f"   Stock actuel: {ancien_stock} → {stock.stock_actuel}")
                    print(f"   Stock réservé: {ancien_reserve} → {stock.stock_reserve}")
                    print(f"   Mouvement créé: ID {mouvement.id_mouvement}")

            print(f"✅ Toutes les réservations consommées pour la facture {facture_numero}")
            return True

        else:
            print(f"ℹ️ Facture {facture_numero} partiellement payée ({total_paye}/{montant_total})")
            return False

    except Exception as e:
        print(f"❌ Erreur consommation stock: {e}")
        import traceback
        traceback.print_exc()
        return False
