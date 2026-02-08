from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from django.db.models import Count, Sum, F, Q, Value , DecimalField
from django.db.models.functions import Coalesce
from core.models.models_tables import GsStock


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_statistiques(request):
    """
    Récupérer les statistiques de stock pour l'entreprise.
    """
    try:
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"error": "ID entreprise manquant"}, status=400)

        stocks = GsStock.objects.filter(id_entreprise=entreprise_id)

        stats = stocks.aggregate(
            total_produits=Count("id_stock"),
            produits_actifs=Count("id_stock", filter=Q(actif=True)),
            alertes_stock=Count("id_stock", filter=Q(stock_actuel__lte=F("stock_limite"))),
            valeur_stock_achat=Coalesce(
                Sum(F("stock_actuel") * F("prix_achat_moyen"), output_field=DecimalField()), 
                Value(0, output_field=DecimalField())
            ),
            valeur_stock_vente=Coalesce(
                Sum(F("stock_actuel") * F("prix_vente_moyen"), output_field=DecimalField()), 
                Value(0, output_field=DecimalField())
            ),
            total_stock_reserve=Coalesce(Sum("stock_reserve", output_field=DecimalField()), Value(0, output_field=DecimalField())),
        )

        return JsonResponse({"statistiques": stats}, status=200)

    except Exception as e:
        print(f"❌ Erreur get_statistiques: {e}")
        return JsonResponse({"error": str(e)}, status=500)
