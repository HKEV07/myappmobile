from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from ..models.HistoriqueDeclarations import HistoriqueDeclarations


@api_view(['DELETE'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def delete_all_declarations(request):
    """
    Supprime toutes les déclarations TVA pour une entreprise donnée (par entreprise_id).
    Exemple : DELETE /api/delete_all_declarations/?entreprise_id=12
    """
    entreprise_id = request.query_params.get("entreprise_id")
    if not entreprise_id:
        return Response({"error": "Le paramètre 'entreprise_id' est requis."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        nb_deleted, _ = HistoriqueDeclarations.objects.filter(societe_id=entreprise_id).delete()
        return Response({
            "success": True,
            "deleted_count": nb_deleted,
            "entreprise_id": entreprise_id
        }, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
