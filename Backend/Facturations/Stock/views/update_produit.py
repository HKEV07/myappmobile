from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from core.models.models_tables import GsStock
import json

@api_view(["PUT"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def update_produit(request, id_stock):
    """Met à jour un produit via Django ORM"""

    try:
        # 📌 1. Récupération entreprise_id depuis les params
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"error": "entreprise_id requis"}, status=400)

        # 📌 2. Récupération JSON du body
        try:
            data = json.loads(request.body)
        except Exception:
            return JsonResponse({"error": "Format JSON invalide"}, status=400)

        # 📌 3. Vérifier que le produit existe et appartient à l’entreprise
        try:
            produit = GsStock.objects.get(id_stock=id_stock, id_entreprise=entreprise_id)
        except GsStock.DoesNotExist:
            return JsonResponse({"error": "Produit non trouvé"}, status=404)

        # 📌 4. Vérifier si la nouvelle ref existe déjà pour un autre produit
        new_ref = data.get("ref")
        if new_ref:
            if GsStock.objects.filter(ref=new_ref, id_entreprise=entreprise_id)\
                               .exclude(id_stock=id_stock)\
                               .exists():
                return JsonResponse(
                    {"error": "Cette référence existe déjà pour un autre produit"},
                    status=409
                )

        # 📌 5. Mise à jour du produit
        for field in [
            "ref", "nom", "type", "categorie", "tva",
            "prix_achat_moyen", "prix_vente_moyen",
            "stock_optimal", "stock_limite", "actif"
        ]:
            if field in data:
                setattr(produit, field, data[field])

        produit.save()

        return JsonResponse(
            {"message": "Produit mis à jour avec succès"},
            status=200
        )

    except Exception as e:
        print("❌ Erreur update_produit:", e)
        return JsonResponse({"error": str(e)}, status=500)
