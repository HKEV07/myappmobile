# app/dashboard/views.py
from django.http import JsonResponse
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from Dashboard.services.get_financial_overview import get_compte_bancaire_par_email, get_financial_overview
from django.views.decorators.csrf import csrf_protect


# -----------------------
# Aperçu financier
# -----------------------
@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def chiffre_affaires(request):
    """
    API pour récupérer le chiffre d'affaires d'une entreprise.
    Paramètres GET :
        - entreprise_id (obligatoire)
        - date_debut (optionnel)
        - date_fin (optionnel)
    """
    try:
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"success": False, "message": "Le paramètre 'entreprise_id' est requis"}, status=400)

        try:
            entreprise_id = int(entreprise_id)
        except ValueError:
            return JsonResponse({"success": False, "message": "'entreprise_id' doit être un entier"}, status=400)

        # Récupération du compte bancaire associé
        compte_bancaire_id = get_compte_bancaire_par_email(entreprise_id)
        if not compte_bancaire_id:
            return JsonResponse({
                "success": False,
                "message": "Aucun compte bancaire associé à cet entreprise"
            }, status=404)

        # Récupération des dates optionnelles
        date_debut = request.GET.get("date_debut")
        date_fin = request.GET.get("date_fin")
        print("Dates reçues :", date_debut, date_fin)

        # Appel du service pour récupérer l'aperçu financier
        overview = get_financial_overview(compte_bancaire_id, entreprise_id, date_debut, date_fin)

        if overview is None:
            return JsonResponse({
                "success": False,
                "message": "Impossible de récupérer l'aperçu financier"
            }, status=500)

        return JsonResponse({"success": True, "data": overview}, status=200)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            "success": False,
            "message": "Erreur serveur lors de la récupération du chiffre d'affaires",
            "details": str(e)
        }, status=500)

