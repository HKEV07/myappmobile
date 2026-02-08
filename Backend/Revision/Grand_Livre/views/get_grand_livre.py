from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from rest_framework.response import Response
from Revision.Grand_Livre.services.generer_grand_livre import generer_grand_livre

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_grand_livre(request):
    """
    Récupère le grand livre d'un compte pour l'entreprise de l'utilisateur connecté,
    entre date_debut et date_fin.
    """
    try:
        entreprise_id = request.GET.get("entreprise_id")

        if entreprise_id is None:
            return Response({"error": "Entreprise non définie pour l'utilisateur"}, status=400)

        # Récupération des paramètres GET
        compte = request.GET.get("compte")
        date_debut = request.GET.get("date_debut")
        date_fin = request.GET.get("date_fin")

        # Vérification des paramètres
        if not compte or not date_debut or not date_fin:
            return Response(
                {"error": "Paramètres manquants (compte, date_debut, date_fin)"},
                status=400
            )

        # Appel du service
        data = generer_grand_livre(entreprise_id, compte, date_debut, date_fin)
        return Response(data)

    except Exception as e:
        return Response({"error": str(e)}, status=500)
