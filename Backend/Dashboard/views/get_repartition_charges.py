# app/dashboard/views.py
from django.http import JsonResponse
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from Dashboard.services.get_repartition_charges_evolution import get_repartition_charges_evolution
from django.views.decorators.csrf import csrf_protect


# -----------------------
# Répartition des charges
# -----------------------
@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def repartition_charges(request):
    """
    API pour le graphique en ligne (LINE CHART)
    Retourne l'évolution temporelle : [{"mois": "Jan", "debits": 5000, "credits": 8000}, ...]
    """
    try:
        period = request.GET.get('period', 'historic')
        entreprise_id = request.GET.get('entreprise_id')

        if not entreprise_id:
            return JsonResponse({"error": "Le paramètre 'entreprise_id' est requis"}, status=400)

        try:
            entreprise_id = int(entreprise_id)
        except ValueError:
            return JsonResponse({"error": "'entreprise_id' doit être un entier"}, status=400)

        if period not in ['7days', '30days', 'historic']:
            return JsonResponse({"error": "Période invalide"}, status=400)

        # Appel du service ORM pour récupérer les données
        data = get_repartition_charges_evolution(period, entreprise_id)
        print(f"✅ Données d'évolution retournées ({period}):", data)

        return JsonResponse({"success": True, "data": data}, status=200)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": "Erreur interne", "details": str(e)}, status=500)