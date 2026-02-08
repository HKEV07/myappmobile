from django.http import JsonResponse
from datetime import datetime
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse
from Revision.Balance.services.get_balance_with_variation import get_balance_with_variation

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def balance_comptable(request):
    try:
        # Récupérer l'entreprise depuis les query params
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"error": "entreprise_id est requis"}, status=400)

        # Récupération des dates
        date_debut_str = request.GET.get("date_debut")
        date_fin_str = request.GET.get("date_fin")

        if not date_debut_str or not date_fin_str:
            return JsonResponse({"error": "date_debut et date_fin sont requis"}, status=400)

        # Conversion en date
        try:
            date_debut = datetime.strptime(date_debut_str, "%Y-%m-%d").date()
            date_fin = datetime.strptime(date_fin_str, "%Y-%m-%d").date()
        except ValueError:
            return JsonResponse({"error": "Le format des dates doit être YYYY-MM-DD"}, status=400)

        # Appel du service
        df = get_balance_with_variation(entreprise_id, date_debut, date_fin)

        if df is None or df.empty:
            # Return empty list with 200 OK (not 404 - no data is not "not found")
            return JsonResponse([], safe=False, status=200)

        # Convertir le DataFrame en liste de dicts
        data = df.to_dict(orient="records")
        return JsonResponse(data, safe=False)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)