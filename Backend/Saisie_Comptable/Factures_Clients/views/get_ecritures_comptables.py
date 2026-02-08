# views.py (Django REST Framework)

from rest_framework.decorators import api_view
from rest_framework.response import Response
from core.models.models_tables import LignesEcritures

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication

@api_view(['GET'])
@authentication_classes([SessionAuthentication])  # Only use session auth
@permission_classes([IsAuthenticated])  
def get_ecritures_comptables(request, facture_id):
    lignes = (
        LignesEcritures.objects
        .select_related('id_ecriture')
        .filter(
            id_ecriture__facture_id=facture_id
        )
        .values(
            'id',
            'id_ecriture_id',
            'compte_comptable',
            'libelle_ligne',
            'debit',
            'credit',
            'tiers_id'
        )
    )
    return Response(list(lignes))
