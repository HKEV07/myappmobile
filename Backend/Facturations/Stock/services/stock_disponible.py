"""
Fonction pour calculer le stock disponible en tenant compte des réservations
"""

from core.models.models_tables import GsStock, GsReservationsStock
from django.db.models import Sum, F, DecimalField
from django.db.models.functions import Coalesce
from decimal import Decimal


def get_stock_disponible(id_stock: int, entreprise_id: int) -> dict:
    """
    Calcule le stock disponible en tenant compte des réservations
    
    Returns:
        {
            "stock_actuel": 1000,
            "stock_reserve": 200,
            "stock_disponible": 800,
            "detailles": {...}
        }
    """
    
    try:
        produit = GsStock.objects.get(id_stock=id_stock, id_entreprise=entreprise_id)
    except GsStock.DoesNotExist:
        return {"error": "Produit non trouvé", "status": 404}
    
    stock_actuel = produit.stock_actuel or 0
    
    # Calcul des réservations actives (non consommées/annulées)
    reservations_actives = GsReservationsStock.objects.filter(
        id_stock=produit,
        id_entreprise=entreprise_id,
        statut_reservation__in=['Réservé', 'Confirmé']  # Actif
    ).aggregate(
        total=Coalesce(Sum('quantite_reservee'), Decimal(0))
    )['total'] or Decimal(0)
    
    stock_reserve = float(reservations_actives) if isinstance(reservations_actives, Decimal) else reservations_actives
    stock_disponible = stock_actuel - stock_reserve
    
    return {
        "id_stock": id_stock,
        "ref": produit.ref,
        "nom": produit.nom,
        "stock_actuel": stock_actuel,
        "stock_reserve": max(0, stock_reserve),  # ← Jamais négatif
        "stock_disponible": max(0, stock_disponible),  # ← Jamais négatif
        "details": {
            "total_reservations": GsReservationsStock.objects.filter(
                id_stock=produit,
                id_entreprise=entreprise_id
            ).count(),
            "alertes": []
        }
    }


def verify_disponibilite_before_mouvement(id_stock: int, quantite: float, entreprise_id: int) -> dict:
    """
    Vérifie si on peut faire une SORTIE de quantité donnée
    
    Returns:
        {
            "disponible": bool,
            "message": str,
            "stock_info": {...}
        }
    """
    
    infos = get_stock_disponible(id_stock, entreprise_id)
    
    if "error" in infos:
        return {"disponible": False, "message": infos["error"], "status": 404}
    
    stock_info = infos
    quantite = float(quantite)
    
    # Vérifications
    if quantite <= 0:
        return {
            "disponible": False,
            "message": "Quantité doit être positive",
            "stock_info": stock_info
        }
    
    if stock_info["stock_disponible"] < quantite:
        return {
            "disponible": False,
            "message": f"Stock insuffisant: {stock_info['stock_disponible']} disponible, {quantite} demandé",
            "stock_info": stock_info
        }
    
    return {
        "disponible": True,
        "message": "✅ Stock disponible",
        "stock_info": stock_info
    }
