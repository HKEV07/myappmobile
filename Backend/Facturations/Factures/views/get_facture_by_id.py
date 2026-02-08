from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
import json

from core.models.models_tables import FacturationFacture


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_facture_by_id(request, facture_id):
    """Récupérer une facture spécifique via l'ORM"""

    try:
        # Récupération via ORM
        try:
            facture = FacturationFacture.objects.get(id=facture_id)
            print("facture info :",facture)
        except FacturationFacture.DoesNotExist:
            return Response({
                "success": False,
                "error": "Facture non trouvée"
            }, status=status.HTTP_404_NOT_FOUND)

        # Convertir en dictionnaire
        facture_data = {
            "id": facture.id,
            "numero": facture.numero,
            "client_name": facture.client_name,
            "client_address": facture.client_address,
            "client_city": facture.client_city,
            "client_country": facture.client_country,
            "client_telephone": facture.client_telephone,
            "client_postalcode": facture.client_postalcode,
            "intitule": facture.intitule,
            "type": facture.type,
            "reglement": facture.reglement,
            "remise": facture.remise,
            "montant_ht": facture.montant_ht,
            "montant_ttc": facture.montant_ttc,
            "statut": facture.statut,
        }

        # Parse JSON fields : items & entreprise
        if facture.items:
            facture_data["items"] = json.loads(facture.items) if isinstance(facture.items, str) else facture.items
        else:
            facture_data["items"] = []

        if facture.entreprise:
            facture_data["entreprise"] = json.loads(facture.entreprise) if isinstance(facture.entreprise, str) else facture.entreprise
        else:
            facture_data["entreprise"] = {}

        # Dates
        facture_data["date"] = facture.date.strftime('%Y-%m-%d') if facture.date else None
        facture_data["date_creation"] = facture.date_creation.strftime('%Y-%m-%d %H:%M:%S') if facture.date_creation else None
        facture_data["date_modification"] = facture.date_modification.strftime('%Y-%m-%d %H:%M:%S') if facture.date_modification else None

        return Response({
            "success": True,
            "facture": facture_data
        }, status=status.HTTP_200_OK)

    except Exception as e:
        print("❌ Erreur API get_facture_by_id :", str(e))
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
