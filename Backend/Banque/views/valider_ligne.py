from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
import json, re
from Banque.services.get_facture import get_facture

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def valider_ligne(request):
    current_user = request.user

    try:
        if not current_user or not hasattr(current_user, 'email'):
            return Response({'success': False, 'message': 'Utilisateur non authentifié'}, status=401)

        data = request.data
        if not data:
            return Response({'success': False, 'message': 'Requête invalide, JSON manquant ou mal formé'}, status=400)

        date = data.get('date')
        libelle = data.get('libelle')
        montant = data.get('montant')
        categorie = data.get('categorie')
        status = data.get('status')
        entreprise_id = data.get('entreprise_id')

        # Nettoyage du montant
        try:
            montant_clean = re.sub(r"[^\d,.-]", "", str(montant))
            montant_clean = montant_clean.replace(",", ".")
            montant = float(montant_clean)
        except (TypeError, ValueError):
            return Response({'success': False, 'message': 'Le montant doit être un nombre valide'}, status=400)

        # Logging sécurisé
        print("=== MOUVEMENT VALIDÉ ===")
        print(f"Utilisateur: {current_user.email}")
        print(f"Date: {date} | Libellé: {libelle} | Montant: {montant} | Catégorie: {categorie} | Status: {status}")
        print("========================")

        # Récupération facture associée via la fonction existante
        data_facture = get_facture(date, libelle, montant, entreprise_id)

        return Response({
            'success': True,
            'message': 'Mouvement validé avec succès',
            'data': json.loads(data_facture)
        }, status=200)

    except ValueError as ve:
        return Response({'success': False, 'message': str(ve)}, status=400)
    except Exception as e:
        print(f"Erreur lors de la validation: {str(e)}")
        return Response({'success': False, 'message': 'Erreur serveur lors de la validation'}, status=500)
