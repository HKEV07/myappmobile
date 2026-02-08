from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from core.models.models_tables import GsStock
import json
from django.utils import timezone


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def create_produit(request):
    if request.method != "POST":
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)

    try:
        # Récupérer entreprise_id depuis l'URL
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"error": "entreprise_id est requis"}, status=400)

        # Lire le JSON UNE SEULE FOIS
        try:
            data = request.data
            print("ddddddddddddddddata :",data)
        except Exception:
            return JsonResponse({"error": "JSON invalide"}, status=400)

        # Champs obligatoires
        if not data.get("ref") or not data.get("nom"):
            return JsonResponse({"error": "Référence et nom sont obligatoires"}, status=400)

        # Vérifier doublon
        if GsStock.objects.filter(ref=data["ref"], id_entreprise=entreprise_id).exists():
            return JsonResponse({"error": "Cette référence existe déjà"}, status=409)

        # Création du produit
        produit = GsStock.objects.create(
            ref=data["ref"],
            nom=data["nom"],
            type=data.get("type", "Produit"),
            categorie=data.get("categorie", ""),
            prix_achat_moyen=data.get("prix_achat_moyen", 0),
            prix_vente_moyen=data.get("prix_vente_moyen", 0),
            tva=data.get("tva", 20),
            stock_actuel=data.get("stock_actuel", 0),
            stock_optimal=data.get("stock_optimal", 0),
            stock_limite=data.get("stock_limite", 5),
            actif=data.get("actif", True),
            id_entreprise=entreprise_id,
        )

        return JsonResponse({
            "message": "Produit créé avec succès",
            "id_stock": produit.id_stock
        }, status=201)

    except Exception as e:
        print("❌ Erreur create_produit:", e)
        return JsonResponse({"error": str(e)}, status=500)
