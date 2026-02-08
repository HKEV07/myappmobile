# views.py (Django REST Framework)

from rest_framework.decorators import api_view
from rest_framework.response import Response
from core.models.models_tables import LignesEcritures

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.db import connection  # For debugging SQL queries

@api_view(['GET'])
@authentication_classes([SessionAuthentication])  # Only use session auth
@permission_classes([IsAuthenticated])
def get_ecritures_comptables(request, facture_id):
    print(f"[DEBUG] Received facture_id: {facture_id}")  # Log the facture_id

    lignes = (
        LignesEcritures.objects
        .select_related('id_ecriture')  # Join with ecritures_comptables
        .filter(
            id_ecriture__facture_id=facture_id,  # Filter by facture_id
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

    # Debugging: Log the SQL query being executed
    print("[DEBUG] Executed SQL Query:", connection.queries[-1])

    # Debugging: Log the resulting data
    lignes_list = list(lignes)
    print(f"[DEBUG] Retrieved {len(lignes_list)} rows:")
    for ligne in lignes_list:
        print(ligne)

    return Response(lignes_list)
