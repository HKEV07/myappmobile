from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
import json
from django.views.decorators.csrf import csrf_protect
from Banque.services.assigned_comment_to_mouvement import assigned_comment_to_mouvement  # Assurez-vous que cette fonction existe et utilise vos modèles Django

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def assigneda_comment_banque(request):
    current_user = request.user

    try:
        data_json = request.data.get('data')
        note = request.data.get('note')
        categorie = request.data.get('categorie')

        if not data_json:
            return Response({'error': 'Aucune donnée JSON fournie'}, status=400)

        da = json.loads(data_json)
        user_info = da.get('user_info')
        mouvement = da.get('mouvementData')

        if not mouvement:
            return Response({'error': 'Données du mouvement manquantes'}, status=400)

        # Extraction des informations
        try:
            current_user_id = user_info["user"]["id"]
            print(f"✅ ID utilisateur: {current_user_id}")
        except KeyError as e:
            return Response({'error': f"Clé manquante dans user_info: {e}"}, status=400)

        # Statut du commentaire
        statu_m = "Done"

        date_operation = mouvement.get("date")
        montant = mouvement.get("montant")
        libelle = mouvement.get("libelle")
        entreprise_id =request.query_params.get("entreprise_id")

        # Appel à la fonction utilitaire pour associer le commentaire au mouvement
        idm = assigned_comment_to_mouvement(
            entreprise_id,
            statu_m,
            note,
            categorie,
            date_operation,
            montant,
            libelle
        )

        return Response({
            "message": "Données reçues",
            "res": idm,
            "user": current_user.email
        }, status=200)

    except Exception as e:
        print(f"❌ Erreur dans assigneda_comment_banque: {e}")
        return Response({'error': 'Erreur interne du serveur'}, status=500)
