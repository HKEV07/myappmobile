from django.db import transaction, models
from django.utils.timezone import now
import json

from core.models.models_tables import (
    Devis,
    GsStock,
    GsMouvementsStock
)


def creer_mouvements_stock_facture(devis_id, entreprise_id, user_id):
    """
    Crée automatiquement les mouvements de stock pour un devis facturé
    ➕ Met à jour le prix moyen de vente
    Version Django ORM
    """

    print(f"📦 CRÉATION MOUVEMENTS STOCK - Devis: {devis_id}, Entreprise: {entreprise_id}")

    try:
        with transaction.atomic():

            # 1. Récupérer le devis
            devis = (
                Devis.objects
                .filter(id=devis_id, entreprise_id=entreprise_id)
                .first()
            )

            if not devis:
                print("❌ Devis non trouvé")
                return False

            client_name = getattr(devis, "client_name", "")
            devis_numero = getattr(devis, "numero", f"Devis-{devis_id}")

            # 2. Parser les items
            items_data = devis.items
            if isinstance(items_data, str):
                try:
                    items = json.loads(items_data)
                except:
                    items = []
            else:
                items = items_data or []

            if not items:
                print("ℹ️ Aucun item dans le devis")
                return True

            print(f"📋 {len(items)} item(s) à traiter")

            # 3. Pour chaque item, créer un mouvement
            for item in items:
                if not isinstance(item, dict):
                    continue

                id_stock = item.get("id_stock")
                if not id_stock:
                    # Item = service
                    continue

                quantite = float(item.get("quantity", 0))
                prix_unitaire = float(item.get("unitPrice", 0))

                if quantite <= 0:
                    continue

                print(f"   • Produit {id_stock}: {quantite} unités à {prix_unitaire} MAD")

                # Charger le stock
                stock = (
                    GsStock.objects
                    .filter(id_stock=id_stock, id_entreprise=entreprise_id)
                    .first()
                )

                if not stock:
                    print(f"   ⚠️ Produit {id_stock} non trouvé")
                    continue

                prix_moyen_vente = stock.prix_vente_moyen or 0
                prix_final = prix_unitaire if prix_unitaire > 0 else prix_moyen_vente

                montant_total = quantite * prix_final

                # 4. Créer le mouvement de sortie
                GsMouvementsStock.objects.create(
                    id_stock=id_stock,
                    type_mouvement="Sortie",
                    quantite=quantite,
                    prix_unitaire=prix_final,
                    montant=montant_total,
                    document=f"Facture depuis {devis_numero}",
                    origine="Automatique",
                    commentaire=f"Vente client {client_name}",
                    date_mouvement=now(),
                    client=client_name,
                    id_entreprise=entreprise_id,
                    created_by=user_id,
                    date_creation=now(),
                )

                print(f"     ✅ Mouvement créé: {quantite} unités")

                # ⭐⭐⭐ Mise à jour du prix moyen de vente ⭐⭐⭐
                mouvements = GsMouvementsStock.objects.filter(
                    id_stock=id_stock,
                    id_entreprise=entreprise_id,
                    type_mouvement="Sortie"
                )

                nouveau_prix_moyen = mouvements.aggregate(price_avg=models.Avg('prix_unitaire'))["price_avg"] or 0

                stock.prix_vente_moyen = nouveau_prix_moyen
                stock.date_modification = now()
                stock.save()

                print(f"     📊 Nouveau prix moyen vente : {nouveau_prix_moyen} MAD")

            print(f"✅ Tous les mouvements de stock créés pour le devis {devis_id}")
            return True

    except Exception as e:
        print(f"❌ ERREUR création mouvements stock: {e}")
        import traceback
        traceback.print_exc()
        return False
