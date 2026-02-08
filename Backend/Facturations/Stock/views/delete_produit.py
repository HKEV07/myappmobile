from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from core.models.models_tables import GsStock ,GsReservationsStock
import json

@api_view(["DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def delete_produit(request, id_stock):

    try:
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"error": "entreprise_id requis"}, status=400)

        # Vérifier que le produit existe
        try:
            produit = GsStock.objects.get(id_stock=id_stock, id_entreprise=entreprise_id)
        except GsStock.DoesNotExist:
            return JsonResponse({"error": "Produit non trouvé"}, status=404)

        # 1️⃣ Supprimer toutes les réservations liées
        GsReservationsStock.objects.filter(id_stock=id_stock).delete()

        # 2️⃣ Supprimer le produit
        produit.delete()

        return JsonResponse({"message": "Produit supprimé avec succès"}, status=200)

    except Exception as e:
        print("❌ Erreur delete_produit:", e)
        return JsonResponse({"error": str(e)}, status=500)
