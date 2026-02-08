from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from rest_framework.response import Response
from datetime import date
from Immobilisations.services import get_immobilisations_by_statut

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def list_immobilisations(request):
    """
    Récupère les immobilisations par statut pour l'entreprise de l'utilisateur.
    """
    entreprise_id = request.query_params.get('entreprise_id')
    if not entreprise_id:
        return Response({"error": "Paramètre 'entreprise_id' requis"}, status=400)

    try:
        immobilisations = get_immobilisations_by_statut(entreprise_id)
        data = []

        for immo in immobilisations:
            data.append({
                "id": immo['id'],
                "facture_id": immo['facture_id'],
                "libelle": immo['libelle'],
                "classe": immo['classe'],
                "compte_immobilisation": immo['compte_immobilisation'],
                "compte_amortissement": immo['compte_amortissement'],
                "compte_dotation": immo['compte_dotation'],
                "valeur_origine": float(immo['valeur_origine']) if immo['valeur_origine'] is not None else None,
                "date_mise_en_service": immo['date_mise_en_service'].isoformat() if isinstance(immo['date_mise_en_service'], date) else None,
                "duree": immo['duree'],
                "methode": immo['methode'],
                "exercice_id": immo['exercice_id'],
                "statut": immo['statut'],
                "montant_ttc": float(immo['facture__montant_ttc']) if immo['facture__montant_ttc'] is not None else None,
                "date_facture": immo['facture__date_facture'].isoformat() if isinstance(immo['facture__date_facture'], date) else None,
                "numero_facture": immo['facture__numero_facture'],
                "fournisseur": immo['facture__tiers__nom'],
                "entreprise_id": immo['facture__entreprise_id']
            })

        return Response(data, status=200)

    except Exception as e:
        print(f"❌ Erreur dans list_immobilisations : {e}")
        return Response({"error": "Erreur lors de la récupération des immobilisations"}, status=500)
