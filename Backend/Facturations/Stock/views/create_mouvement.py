from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from django.db import transaction
from django.db.models import Avg
from core.models.models_tables import GsStock, GsMouvementsStock
from Facturations.Stock.services.calculate_cump import calculate_cump_for_product, get_cost_of_sold_units
from datetime import datetime
from decimal import Decimal


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def create_mouvement(request):
    try:
        user = request.user
        id_utilisateur = user.id
        entreprise_id = request.GET.get("entreprise_id")

        if not entreprise_id:
            return JsonResponse({"error": "ID entreprise manquant"}, status=400)
        data = request.data

        # Champs obligatoires
        required = ["id_stock", "type_mouvement", "quantite", "prix_unitaire", "date_mouvement"]
        for f in required:
            if f not in data or data[f] in [None, ""]:
                return JsonResponse({"error": f"Le champ '{f}' est obligatoire"}, status=400)

        # 🔎 Vérifier si le produit appartient à l'entreprise
        try:
            produit = GsStock.objects.get(id_stock=data["id_stock"], id_entreprise=entreprise_id)
        except GsStock.DoesNotExist:
            return JsonResponse({"error": "Produit introuvable"}, status=404)

        quantite = float(data["quantite"])
        prix_unitaire = float(data["prix_unitaire"])
        montant = quantite * prix_unitaire

        # Calcul du stock
        stock_actuel = produit.stock_actuel or 0

        if data["type_mouvement"] == "Entrée":
            nouveau_stock = stock_actuel + quantite
        else:
            nouveau_stock = stock_actuel - quantite
            if nouveau_stock < 0:
                return JsonResponse({
                    "error": f"Stock insuffisant : {stock_actuel}, demandé : {quantite}"
                }, status=400)

        # 🎯 Transaction atomique : tout réussit ou tout annule
        with transaction.atomic():

            # 1️⃣ Créer le mouvement
            mouvement = GsMouvementsStock.objects.create(
                id_stock=produit,
                type_mouvement=data["type_mouvement"],
                quantite=quantite,
                prix_unitaire=prix_unitaire,
                montant=montant,
                document=data.get("document", ""),
                origine=data.get("origine", "Manuel"),
                commentaire=data.get("commentaire", ""),
                date_mouvement=data["date_mouvement"],
                fournisseur=data.get("fournisseur", ""),
                client=data.get("client", ""),
                id_entreprise=entreprise_id,
                created_by=id_utilisateur,
            )

            # 2️⃣ Mettre à jour le stock du produit
            produit.stock_actuel = nouveau_stock
            produit.save(update_fields=["stock_actuel"])

            # 3️⃣ MISE À JOUR INTELLIGENTE DES PRIX MOYENS
            if data["type_mouvement"] == "Entrée":
                # ✅ ENTRÉE: Calculer le CUMP (Coût Moyen Pondéré)
                nouveau_cump = calculate_cump_for_product(produit, quantite, prix_unitaire)
                produit.prix_achat_moyen = nouveau_cump
                produit.save(update_fields=["prix_achat_moyen"])
                
                print(f"📊 CUMP mis à jour: {produit.prix_achat_moyen} MAD pour {produit.ref}")

            else:  # Sortie
                # ✅ SORTIE: Garder le CUMP comme coût de la sortie
                # Le prix_unitaire enregistré est le prix de vente
                # Le coût réel = CUMP au moment de la sortie
                
                cout_reel = get_cost_of_sold_units(produit, quantite)
                
                # Enregistrer aussi le coût réel dans le mouvement
                mouvement.cout_reel = cout_reel
                mouvement.save(update_fields=["cout_reel"])
                
                cout_unitaire = cout_reel / Decimal(str(quantite)) if quantite > 0 else Decimal(0)
                print(f"📤 SORTIE {produit.ref}: {quantite} unités")
                print(f"   Prix vente: {prix_unitaire} MAD | Coût réel: {cout_unitaire} MAD")
                
                # Mettre à jour prix_vente_moyen (moyenne simple des sorties)
                avg_vente = (
                    GsMouvementsStock.objects.filter(
                        id_stock=produit,
                        type_mouvement="Sortie",
                        id_entreprise=entreprise_id
                    )
                    .aggregate(avg=Avg("prix_unitaire"))["avg"] or Decimal(0)
                )
                produit.prix_vente_moyen = Decimal(str(avg_vente)) if avg_vente else Decimal(0)
                produit.save(update_fields=["prix_vente_moyen"])

        return JsonResponse({
            "message": "Mouvement créé avec succès",
            "id_mouvement": mouvement.id_mouvement,
            "nouveau_stock": nouveau_stock,
        }, status=201)

    except Exception as e:
        print("❌ Erreur create_mouvement :", e)
        return JsonResponse({"error": str(e)}, status=500)
