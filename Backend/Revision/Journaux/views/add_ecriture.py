from django.http import JsonResponse

from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse
from Revision.Journaux.services.create_ecriture import add_ecriture_service

@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def add_ecriture_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)

    # récupérer entreprise_id depuis les params
    entreprise_id = request.GET.get("entreprise_id")
    if not entreprise_id:
        return JsonResponse({"error": "Param entreprise requis"}, status=400)

    # Utiliser request.data (DRF) pour supporter JSON et form-data
    data = request.data
    if not isinstance(data, dict):
        return JsonResponse({"error": "Payload invalide"}, status=400)

    journal_id = data.get("journal_id")
    date_ecriture = data.get("date_ecriture")
    libelle = data.get("libelle")
    piece = data.get("piece")
    compte = data.get("compte")
    debit = data.get("debit", 0)
    credit = data.get("credit", 0)
    status = data.get("status", "Prévu")
    exercice_id = data.get("exercice_id")
    libelle_ligne = data.get("libelle_ligne")
    tiers_id = data.get("tiers_id")

    result, status_code = add_ecriture_service(
        entreprise_id=entreprise_id,
        journal_id=journal_id,
        date_ecriture=date_ecriture,
        libelle=libelle,
        compte=compte,
        debit=debit,
        credit=credit,
        piece=piece,
        status=status,
        exercice_id=exercice_id,
        libelle_ligne=libelle_ligne,
        tiers_id=tiers_id
    )

    return JsonResponse(result, safe=False, status=status_code)
