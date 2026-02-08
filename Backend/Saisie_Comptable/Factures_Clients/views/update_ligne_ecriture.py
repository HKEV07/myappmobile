# views.py (DRF)

from rest_framework.decorators import api_view , authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication

from rest_framework.response import Response
from rest_framework import status
from Saisie_Comptable.Factures_Clients.services.update_ecriture_comptable import update_ligne_by_facture

@api_view(["PUT"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def update_ligne_ecriture(request, facture_id, ligne_id):
    data = request.data
    updated = update_ligne_by_facture(facture_id, ligne_id, data)

    if not updated:
        return Response(
            {"error": "Ligne non trouvée pour cette facture"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(updated, status=status.HTTP_200_OK)
