# views.py (DRF)

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from Saisie_Comptable.Factures_Clients.services.add_ligne_facture import add_ligne_facture_service

@api_view(["POST"])
@authentication_classes([SessionAuthentication])  # Only use session auth
@permission_classes([IsAuthenticated])  
def add_ligne_facture(request, facture_id):
    data = request.data
    print( "data received in add_ligne_facture view:", data )
    new_ligne = add_ligne_facture_service(facture_id, data)

    if not new_ligne:
        return Response(
            {"error": "Facture non trouvée"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(new_ligne, status=status.HTTP_201_CREATED)
