from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from core.models.models_tables import Factures, PlanComptable
import json

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_facture_by_numero(request):
    """
    Récupère une facture par son numéro
    """
    try:
        numero_facture = request.query_params.get('numero')
        entreprise_id = request.query_params.get('entreprise_id')

        if not numero_facture or not entreprise_id:
            return Response({
                'success': False,
                'error': 'Paramètres manquants'
            }, status=400)

        print(f"🔍 Recherche facture: {numero_facture} pour entreprise {entreprise_id}")

        # 🔹 Chercher la facture
        facture = Factures.objects.filter(
            numero_facture=numero_facture,
            entreprise_id=entreprise_id
        ).first()

        if not facture:
            return Response({
                'success': False,
                'error': 'Facture non trouvée'
            }, status=404)

        # 📌 Récupérer le compte tiers
        compte_tiers = None
        if facture.tiers_id:
            if facture.type_facture == 'vente':
                # Pour une vente, le tiers est un CLIENT → compte 411xxx
                compte = PlanComptable.objects.filter(
                    entreprise_id=entreprise_id,
                    compte_principal__startswith='411'
                ).first()
            elif facture.type_facture == 'achat':
                # Pour un achat, le tiers est un FOURNISSEUR → compte 401xxx
                compte = PlanComptable.objects.filter(
                    entreprise_id=entreprise_id,
                    compte_principal__startswith='401'
                ).first()
            else:
                compte = None
            
            if compte:
                compte_tiers = compte.compte_principal

        facture_data = {
            'id': facture.id,
            'date': facture.date_facture.strftime('%d/%m/%Y') if facture.date_facture else None,
            'numero_facture': facture.numero_facture,
            'libelle': facture.numero_facture,
            'montant': float(facture.montant_ttc) if facture.montant_ttc else 0,
            'compte_tiers': compte_tiers,
        }

        return Response({
            'success': True,
            'facture': facture_data
        }, status=200)

    except Exception as e:
        print(f"❌ Erreur lors de la récupération: {str(e)}")
        import traceback
        traceback.print_exc()
        return Response({
            'success': False,
            'error': str(e)
        }, status=500)
