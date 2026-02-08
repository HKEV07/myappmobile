from rest_framework.decorators import api_view , authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication

from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from core.models.models_tables import LignesFactures


@api_view(["DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def delete_ligne_facture(request, ligne_id):
    """
    Suppression d'une ligne de facture (ORM)
    """
    ligne = get_object_or_404(LignesFactures, id_ligne=ligne_id)

    ligne.delete()

    return Response(
        {
            "message": "Ligne de facture supprimée avec succès",
            "id_ligne": ligne_id
        },
        status=status.HTTP_200_OK
    )
