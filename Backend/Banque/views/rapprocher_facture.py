from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.views.decorators.csrf import csrf_protect
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from Banque.services.update_statut_rapprochement import update_statut_rapprochement

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def rapprocher_facture(request):
    current_user = request.user
    try:
        data = request.data
        id_f = data.get("ID_F")
        date_paiement = data.get("Date Paiement")
        libelle = data.get("Libellé Mouvement")
        montant = data.get("Montant Facture")

        if not (date_paiement and libelle and montant):
            return Response({"error": "Données manquantes"}, status=400)

        # Appel de la fonction qui met à jour le statut
        update_statut_rapprochement(
            user_id=current_user.id,
            email=current_user.email,
            facture_id=id_f,
            date_paiement=date_paiement,
            libelle=libelle,
            montant=montant,
            new_status="Done"
        )

        return Response({
            "message": "Rapprochement enregistré",
            "id": "f",
            "user": current_user.email
        }, status=201)

    except Exception as e:
        return Response({"error": str(e)}, status=500)
