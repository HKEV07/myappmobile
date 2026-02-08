from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from Banque.services.delete_connections import delete_connections  # Assurez-vous que cette fonction existe et utilise

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def rejeter_facture(request):
    try:
        current_user = request.user
        data = request.data  # récupération des données envoyées par le frontend

        paiements_facture_id = data.get("Paiements facture id")
        if not paiements_facture_id:
            return Response({"error": "Données manquantes"}, status=400)

        print("data :", data)
        print(f'Paiements_facture_id de la liaison est : {paiements_facture_id}')

        resultat = delete_connections(paiements_facture_id, current_user.email)
        print("delete links successful :", resultat)

        return Response({
            "message": "Rejetement enregistré",
            "id": "f",
            "user": current_user.email
        }, status=201)

    except Exception as e:
        return Response({"error": str(e)}, status=500)
