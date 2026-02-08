# views.py (DRF)

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from Saisie_Comptable.Factures_Clients.services.delete_ligne_ecriture import delete_ligne_by_facture

@api_view(["DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def delete_ligne_ecriture(request, ligne_id):
    deleted = delete_ligne_by_facture(ligne_id)

    if not deleted:
        return Response(
            {"error": "Ligne non trouvée"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(deleted, status=status.HTTP_200_OK)
