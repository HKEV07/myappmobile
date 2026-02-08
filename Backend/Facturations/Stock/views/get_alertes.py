from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from django.db.models import F, Value ,DecimalField
from django.db.models.functions import Coalesce
from core.models.models_tables import GsStock

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_alertes(request):
    """
    Récupérer les produits en alerte de stock pour l'entreprise.
    """
    try:
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"error": "ID entreprise manquant"}, status=400)

        # Filtrer les produits actifs dont le stock actuel <= stock limite
        alertes_qs = (
            GsStock.objects
            .filter(id_entreprise=entreprise_id, actif=True, stock_actuel__lte=F("stock_limite"))
            .annotate(
                stock_reserve_val=Coalesce(F("stock_reserve"), Value(0), output_field=DecimalField())
            )
            .order_by("stock_actuel")
            .values(
                "id_stock",
                "ref",
                "nom",
                "stock_actuel",
                "stock_reserve_val",
                "stock_limite",
                "stock_optimal",
            )
        )

        alertes_list = list(alertes_qs)

        return JsonResponse({"alertes": alertes_list}, status=200)

    except Exception as e:
        print(f"❌ Erreur get_alertes: {e}")
        return JsonResponse({"error": str(e)}, status=500)
