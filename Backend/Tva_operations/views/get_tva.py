# views/tva.py

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from Tva_operations.services.afficher_tva_deductible import afficher_tva_deductible


@csrf_protect
@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_tva(request):
    """
    Récupère les données de TVA (collectée ou déductible) pour un utilisateur authentifié.
    Exemple d'appel :
      /api/tva/?year=2024&month=10&type=collectee
    """

    try:
        # Récupération des paramètres GET
        year = request.GET.get("year")
        entreprise_id = request.GET.get("entreprise_id")
        month = request.GET.get("month")
        tva_type = request.GET.get("type")  # collectee / deductible / recap

        # Validation simple
        if not year or not month or not tva_type:
            return Response(
                {"error": "Les paramètres 'year', 'month' et 'type' sont requis."},
                status=400
            )

        # Normalisation du type
        if tva_type == "collectee":
            tva_type = "collectée"
        elif tva_type == "deductible":
            tva_type = "déductible"
        elif tva_type == "recap":
            tva_type = 1

        current_user = request.user  # L’utilisateur connecté (objet User)
        print("📥 Données reçues du front :", year, month, tva_type)
        print("👤 entreprise Id :", entreprise_id)

        # Appel de la fonction métier
        data = afficher_tva_deductible(year, month, tva_type, entreprise_id)

        print("📊 Résultat de la fonction :", data)

        return Response({
            "data": data,
            "user": current_user.email,
            "status": "success"
        }, status=200)

    except Exception as e:
        print("❌ Erreur dans get_tva :", e)
        return Response(
            {"error": str(e), "status": "error"},
            status=500
        )
