"""
Service pour calculer le Coût Moyen Pondéré (CUMP)

Formule CUMP:
CUMP = (Stock_ancien × Prix_ancien + Quantité_entrée × Prix_entrée) / Stock_nouveau
"""

from django.db.models import Sum, F, DecimalField
from django.db.models.functions import Cast
from decimal import Decimal
from core.models.models_tables import GsStock, GsMouvementsStock


def calculate_cump_for_product(produit: GsStock, new_quantity: float, new_price: float) -> Decimal:
    """
    Calcule le nouveau CUMP lors d'une entrée de stock
    
    Args:
        produit: Instance GsStock
        new_quantity: Quantité entrante (float)
        new_price: Prix unitaire de l'entrée (float)
    
    Returns:
        Decimal: Nouveau CUMP
    """
    
    old_stock = produit.stock_actuel or 0
    old_cump = produit.prix_achat_moyen or Decimal(0)
    
    new_quantity = float(new_quantity)
    new_price = float(new_price)
    
    # Cas 1: Premier achat (stock vide)
    if old_stock == 0 or old_cump == 0:
        return Decimal(str(new_price))
    
    # Cas 2: Entrée normale - Formule CUMP
    total_quantity = old_stock + new_quantity
    if total_quantity <= 0:
        return Decimal(str(new_price))
    
    # CUMP = (ancien_stock × ancien_cump + quantité_entrée × prix_entrée) / stock_total
    new_cump = (
        (Decimal(str(old_stock)) * old_cump + Decimal(str(new_quantity)) * Decimal(str(new_price)))
        / Decimal(str(total_quantity))
    )
    
    return new_cump.quantize(Decimal('0.01'))


def recalculate_all_cump(entreprise_id: int) -> dict:
    """
    Recalcule le CUMP pour TOUS les produits d'une entreprise
    À utiliser en migration ou correction de données
    
    Args:
        entreprise_id: ID de l'entreprise
    
    Returns:
        dict: {produits_traités, erreurs, rapport}
    """
    
    products = GsStock.objects.filter(id_entreprise=entreprise_id)
    
    rapport = {
        "produits_traites": 0,
        "produits_erreur": 0,
        "montant_ajuste": Decimal(0),
        "erreurs": []
    }
    
    for produit in products:
        try:
            # Récupérer toutes les entrées triées par date
            entrees = GsMouvementsStock.objects.filter(
                id_stock=produit,
                type_mouvement="Entrée",
                id_entreprise=entreprise_id
            ).order_by('date_mouvement', 'id_mouvement')
            
            if not entrees.exists():
                rapport["produits_traites"] += 1
                continue
            
            # Recalculer le CUMP en rejouant toutes les entrées
            stock_cumule = 0
            cump = Decimal(0)
            
            for entree in entrees:
                qty = float(entree.quantite or 0)
                prix = float(entree.prix_unitaire or 0)
                
                if qty <= 0:
                    continue
                
                # Appliquer la formule CUMP
                ancien_stock = stock_cumule
                ancien_cump = cump
                
                stock_cumule += qty
                
                if stock_cumule <= 0:
                    continue
                
                cump = (
                    (Decimal(str(ancien_stock)) * ancien_cump + Decimal(str(qty)) * Decimal(str(prix)))
                    / Decimal(str(stock_cumule))
                ).quantize(Decimal('0.01'))
            
            # Mettre à jour le CUMP du produit
            ancien_cump = produit.prix_achat_moyen or Decimal(0)
            
            if cump != ancien_cump:
                ecart = abs(cump - ancien_cump)
                rapport["montant_ajuste"] += ecart * Decimal(str(produit.stock_actuel or 0))
                
                produit.prix_achat_moyen = cump
                produit.save(update_fields=["prix_achat_moyen"])
                
                print(f"✅ {produit.ref} ({produit.nom}): CUMP {ancien_cump} → {cump}")
            
            rapport["produits_traites"] += 1
            
        except Exception as e:
            rapport["produits_erreur"] += 1
            rapport["erreurs"].append({
                "id_stock": produit.id_stock,
                "nom": produit.nom,
                "erreur": str(e)
            })
            print(f"❌ Erreur {produit.ref}: {e}")
    
    return rapport


def get_cost_of_sold_units(produit: GsStock, qty_sold: float) -> Decimal:
    """
    Récupère le coût réel des unités vendues (FIFO-like avec CUMP)
    
    Utilise le CUMP de l'époque de la vente
    
    Args:
        produit: Instance GsStock
        qty_sold: Quantité vendue
    
    Returns:
        Decimal: Coût total des unités vendues
    """
    
    cump_actuel = produit.prix_achat_moyen or Decimal(0)
    cout_total = Decimal(str(qty_sold)) * cump_actuel
    
    return cout_total.quantize(Decimal('0.01'))
