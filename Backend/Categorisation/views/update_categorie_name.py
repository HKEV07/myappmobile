from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from Categorisation.services.update_categorie_name import update_categorie_name

@api_view(['PUT'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def update_category(request, id_categorie_groupe):
    nom_categorie = request.data.get("nom_categorie")
    if not nom_categorie:
        return Response({"error": "Missing 'nom_categorie'"}, status=400)
    
    try:
        updated = update_categorie_name(id_categorie_groupe, nom_categorie)
        if updated:
            return Response({"message": "Category updated successfully"}, status=200)
        else:
            return Response({"error": "Category not found"}, status=404)
    except Exception as e:
        return Response({"error": str(e)}, status=500)
