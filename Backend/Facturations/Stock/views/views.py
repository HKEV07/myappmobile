from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import json
# from .models import Stock
from core.models.models_tables import GsStock

@require_http_methods(["POST"])
@csrf_exempt
def verify_stock_batch(request):
    """
    Vérifie le stock disponible pour plusieurs produits en une seule requête
    Body: [{"id_stock": 1, "quantity": 5}, {"id_stock": 2, "quantity": 3}]
    """
    try:
        data = json.loads(request.body)
        items = data.get('items', [])
        
        if not items:
            return JsonResponse({
                'success': False,
                'error': 'Aucun produit à vérifier'
            }, status=400)
        
        results = []
        
        for item in items:
            id_stock = item.get('id_stock')
            quantity_requested = item.get('quantity', 0)
            
            if not id_stock:
                continue
                
            try:
                produit = GsStock.objects.get(id_stock=id_stock)
                stock_disponible = (produit.stock_actuel or 0) - (produit.stock_reserve or 0)
                
                results.append({
                    'id_stock': id_stock,
                    'designation': produit.nom,
                    'stock_disponible': stock_disponible,
                    'quantity_requested': quantity_requested,
                    'valid': stock_disponible >= quantity_requested,
                    'message': f"Stock insuffisant pour {produit.nom}. Disponible: {stock_disponible}, Demandé: {quantity_requested}" if stock_disponible < quantity_requested else None
                })
                
            except Stock.DoesNotExist:
                results.append({
                    'id_stock': id_stock,
                    'valid': False,
                    'message': f"Produit avec ID {id_stock} non trouvé"
                })
        
        # Vérifier si tous les items sont valides
        all_valid = all(r['valid'] for r in results)
        invalid_items = [r for r in results if not r['valid']]
        
        return JsonResponse({
            'success': all_valid,
            'results': results,
            'invalid_items': invalid_items
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Format JSON invalide'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)