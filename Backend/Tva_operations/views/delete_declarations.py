from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from Tva_operations.models.HistoriqueDeclarations import HistoriqueDeclarations

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_declaration(request, declaration_id):
    try:
        declaration = HistoriqueDeclarations.objects.get(id=declaration_id)
        declaration.delete()
        return Response({'success': True, 'message': 'Déclaration supprimée.'}, status=status.HTTP_200_OK)
    except HistoriqueDeclarations.DoesNotExist:
        return Response({'success': False, 'error': 'Déclaration non trouvée.'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'success': False, 'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)