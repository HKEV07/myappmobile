from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.http import JsonResponse
from core.models.models_tables import GsStock

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_produit(request, id_stock):
    """
    Récupérer un produit spécifique avec fallback JWT + entreprise_id param
    """
    try:
        # Récupération du paramètre entreprise_id
        entreprise_id = request.GET.get("entreprise_id")

        if not entreprise_id:
            return JsonResponse(
                {"error": "entreprise_id est requis dans les paramètres GET"},
                status=400
            )

        # 4️⃣ Récupérer les infos du produit
        produit = GsStock.objects.filter(
            id_stock=id_stock,
            id_entreprise=entreprise_id
        ).first()

        if not produit:
            return JsonResponse(
                {"error": "Produit non trouvé"},
                status=404
            )

        # Formatage (similaire à ton SQL)
        data = {
            "id_stock": produit.id_stock,
            "ref": produit.ref,
            "nom": produit.nom,
            "type": produit.type,
            "categorie": produit.categorie,
            "prix_achat_moyen": float(produit.prix_achat_moyen or 0),
            "prix_vente_moyen": float(produit.prix_vente_moyen or 0),
            "tva": float(produit.tva or 0),
            "stock_actuel": produit.stock_actuel,
            "stock_reserve": float(produit.stock_reserve or 0),
            "stock_optimal": produit.stock_optimal,
            "stock_limite": produit.stock_limite,
            "actif": produit.actif,
            "date_creation": produit.date_creation,
            "date_modification": produit.date_modification,
        }

        return JsonResponse({"produit": data}, status=200)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse(
            {"error": f"Erreur interne : {e}"},
            status=500
        )
