from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from rest_framework.response import Response
from Revision.Grand_Livre.services.recuperer_comptes_utilises import recuperer_comptes_utilises

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_comptes(request):
    """
    Récupère tous les comptes comptables utilisés pour l'entreprise de l'utilisateur connecté.
    """
    try:
        # Récupération de l'entreprise depuis l'utilisateur connecté
        entreprise_id = request.GET.get("entreprise_id")

        print("Entreprise ID:", entreprise_id)
        if entreprise_id is None:
            return Response({"error": "Entreprise non définie pour l'utilisateur"}, status=400)

        comptes = recuperer_comptes_utilises(entreprise_id)
        return Response(comptes)

    except Exception as e:
        return Response({"error": str(e)}, status=500)
