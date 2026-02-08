from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect

from PlanComptable.services.save_plan_comptable_service import save_plan_comptable_service

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def save_plan_comptable(request):
    """
    API endpoint pour sauvegarder les comptes du plan comptable.
    Utilise des requêtes SQL brutes via django.db.connection.
    """
    try:
        data = request.data
        email = data.get("email")
        comptes = data.get("comptes")

        if not email:
            return Response({"success": False, "message": "Email manquant"}, status=status.HTTP_400_BAD_REQUEST)

        entreprise_id = get_entreprise_by_email(email)
        if not entreprise_id:
            return Response({"success": False, "message": "Entreprise introuvable"}, status=status.HTTP_404_NOT_FOUND)

        if not comptes or not isinstance(comptes, list):
            return Response({"success": False, "message": "Liste de comptes invalide"}, status=status.HTTP_400_BAD_REQUEST)

        # Appel du service
        result = save_plan_comptable_service(comptes, entreprise_id)

        message = f"Sauvegarde terminée : {result['ajoutes']} comptes ajoutés, {result['ignores']} ignorés"

        response_data = {
            "success": True,
            "message": message,
            "stats": {
                "total_traites": len(comptes),
                "ajoutes": result["ajoutes"],
                "ignores": result["ignores"],
                "erreurs_count": len(result["erreurs"]),
            },
        }

        if len(result["erreurs"]) <= 10:
            response_data["erreurs"] = result["erreurs"]

        return Response(response_data, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            "success": False,
            "message": f"Erreur serveur : {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
