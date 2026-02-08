# app/achats/views/update_achats.py
import json
from django.http import JsonResponse
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from Achats.services.update_achat import update_achat_by_id

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def update_achats(request,facture_id):
    """
    Route sécurisée pour mettre à jour une facture achat existante.
    """
    # Récupération des données JSON depuis la requête
    try:
        data = json.loads(request.body)
        print("Données reçues pour la mise à jour de la facture:", data)
    except json.JSONDecodeError:
        return JsonResponse({"error": "❌ Format JSON invalide"}, status=400)

    # facture_id = data.get("facture_id")
    if not facture_id:
        return JsonResponse({"error": "❌ L'ID de la facture est requis"}, status=400)

    # Mise à jour des informations de la facture
    try:
        updated_facture = update_achat_by_id(facture_id, data)
        return JsonResponse({"message": "✅ Facture mise à jour avec succès", "facture": updated_facture})
    except Exception as e:
        return JsonResponse({"error": f"❌ Erreur lors de la mise à jour de la facture: {str(e)}"}, status=500)