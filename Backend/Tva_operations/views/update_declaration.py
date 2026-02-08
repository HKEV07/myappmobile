# views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from Tva_operations.models.HistoriqueDeclarations import HistoriqueDeclarations
from ..serializers import HistoriqueDeclarationSerializer

@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_declaration(request, pk):
    try:
        # Récupérer la déclaration existante
        try:
            declaration = HistoriqueDeclarations.objects.get(pk=pk)
        except HistoriqueDeclarations.DoesNotExist:
            return Response(
                {"error": "Déclaration non trouvée"},
                status=status.HTTP_404_NOT_FOUND
            )

        # Sérialiser et mettre à jour les champs
        serializer = HistoriqueDeclarationSerializer(declaration, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "✅ Déclaration mise à jour avec succès",
                "id": declaration.id,
                "nom": serializer.validated_data.get('nom', declaration.nom),
                "date": serializer.validated_data.get('date_action', declaration.date_action),
                "periode": serializer.validated_data.get('periode', declaration.periode),
                "annee": serializer.validated_data.get('annee', declaration.annee),
                "regime": serializer.validated_data.get('regime', declaration.regime)
            }, status=status.HTTP_200_OK)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        print("❌ Erreur :", e)
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)