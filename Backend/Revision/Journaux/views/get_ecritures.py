# views/get_ecritures_view.py

from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse
from Revision.Journaux.services.get_ecritures import get_ecritures_service

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_ecritures_view(request):
    entreprise_id = request.GET.get("entreprise_id")
    if not entreprise_id:
            return JsonResponse({"error": "entreprise_id param required"}, status=400)

    print(f"📥 Récupération des écritures pour l'entreprise ID: {entreprise_id}")

    date_debut = request.GET.get("date_debut")
    date_fin = request.GET.get("date_fin")
    journal_id = request.GET.get("journal_id")

    data, status = get_ecritures_service(
        entreprise_id=entreprise_id,
        date_debut=date_debut,
        date_fin=date_fin,
        journal_id=journal_id,
    )

    return JsonResponse(data, safe=False, status=status)
