# myapp/views.py
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from Categorisation.services.delete_categorie_by_id import delete_categorie_by_id

@api_view(['DELETE'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def delete_category(request, id_categorie_groupe):
    entreprise_id = request.query_params.get('entreprise_id')
    if not entreprise_id:
        return Response({"error": "Missing entreprise_id"}, status=400)

    try:
        entreprise_id = int(entreprise_id)
    except ValueError:
        return Response({"error": "Invalid entreprise_id"}, status=400)

    try:
        deleted = delete_categorie_by_id(id_categorie_groupe, entreprise_id)
        if deleted:
            return Response({"message": "Category deleted successfully"}, status=200)
        else:
            return Response({"error": "Category not found"}, status=404)
    except Exception as e:
        return Response({"error": str(e)}, status=500)
