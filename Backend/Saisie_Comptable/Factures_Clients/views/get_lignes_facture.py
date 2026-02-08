# views.py (DRF)

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from Saisie_Comptable.Factures_Clients.services.get_lignes_factures import get_lignes_factures

@api_view(["GET"])
def api_get_lignes_factures(request, facture_id):
    lignes = get_lignes_factures(facture_id)
    return Response(lignes, status=status.HTTP_200_OK)
