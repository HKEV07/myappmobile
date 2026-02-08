from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from core.models.models_tables import Devis

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated

@method_decorator(csrf_protect, name="dispatch")
class LastDevisNumberAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    def get(self, request):
        entreprise_id = request.query_params.get("entreprise_id")

        if not entreprise_id:
            return Response(
                {"success": False, "error": "Le paramètre entreprise_id est requis"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            entreprise_id_int = int(entreprise_id)
        except ValueError:
            return Response(
                {"success": False, "error": "L'entreprise_id doit être un nombre entier"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Récupérer le dernier devis
        last_devis = (
            Devis.objects.filter(entreprise_0_id=entreprise_id_int)  # use entreprise_0_id
            .order_by('-date_creation', '-id')
            .first()
        )


        if last_devis:
            return Response(
                {
                    "success": True,
                    "hasDevis": True,
                    "lastNumber": last_devis.numero,
                    "message": f"Dernier numéro: {last_devis.numero}"
                },
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                {
                    "success": True,
                    "hasDevis": False,
                    "lastNumber": None,
                    "message": "Aucun devis existant, premier devis"
                },
                status=status.HTTP_200_OK
            )
