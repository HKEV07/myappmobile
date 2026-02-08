"""
Endpoint pour obtenir le stock disponible (tenant compte des réservations)
"""

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from Facturations.Stock.services.stock_disponible import get_stock_disponible, verify_disponibilite_before_mouvement


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_stock_disponible_view(request, id_stock):
    """
    Récupère le stock disponible d'un produit (avec réservations)
    
    Query params:
        - entreprise_id: ID de l'entreprise (requis)
    """
    
    entreprise_id = request.GET.get("entreprise_id")
    if not entreprise_id:
        return JsonResponse({"error": "entreprise_id requis"}, status=400)
    
    infos = get_stock_disponible(int(id_stock), int(entreprise_id))
    
    if "error" in infos:
        return JsonResponse({"error": infos["error"]}, status=404)
    
    return JsonResponse({
        "success": True,
        "stock": infos
    }, status=200)


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def verify_stock_disponible_view(request):
    """
    Vérifie si on peut faire une sortie de stock
    
    Body:
        {
            "id_stock": 1,
            "quantite": 100,
            "entreprise_id": 1
        }
    """
    
    data = request.data
    
    required = ["id_stock", "quantite", "entreprise_id"]
    for field in required:
        if field not in data:
            return JsonResponse({"error": f"Champ '{field}' requis"}, status=400)
    
    resultat = verify_disponibilite_before_mouvement(
        int(data["id_stock"]),
        float(data["quantite"]),
        int(data["entreprise_id"])
    )
    
    return JsonResponse(resultat, status=200)
