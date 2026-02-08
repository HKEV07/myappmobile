from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from Categorisation.services.delete_group import delete_group_by_name

@api_view(['DELETE'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def delete_group(request):
    nom_groupe = request.query_params.get('nom_groupe')
    entreprise_id = request.query_params.get('entreprise_id')

    if not nom_groupe or not entreprise_id:
        return Response({"error": "Paramètres manquants"}, status=400)

    try:
        deleted = delete_group_by_name(nom_groupe, entreprise_id)
        if deleted:
            return Response({"message": f'Groupe "{nom_groupe}" supprimé avec succès !'}, status=200)
        else:
            return Response({"error": "Groupe introuvable"}, status=404)
    except Exception as e:
        return Response({"error": str(e)}, status=500)
