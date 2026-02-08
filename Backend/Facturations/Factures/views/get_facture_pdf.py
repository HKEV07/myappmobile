from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import FacturationFacture, DocumentsImportes


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_facture_pdf(request, facture_id):
    try:
        # Récupérer entreprise_id
        entreprise_id = request.query_params.get('entreprise_id') or request.headers.get('Entreprise-ID')

        if not entreprise_id:
            return Response({
                "success": False,
                "error": "Entreprise ID requis"
            }, status=status.HTTP_400_BAD_REQUEST)

        # Récupérer la facture
        facture = FacturationFacture.objects.get(id=facture_id, entreprise_0_id=entreprise_id)


        if not facture or not facture.id_doc:
            return Response({
                "success": False,
                "error": "PDF non trouvé pour cette facture"
            }, status=status.HTTP_404_NOT_FOUND)

        # Récupérer le document
        document = DocumentsImportes.objects.filter(
            id_document=facture.id_doc
        ).first()

        if not document:
            return Response({
                "success": False,
                "error": "Document non trouvé"
            }, status=status.HTTP_404_NOT_FOUND)

        return Response({
            "success": True,
            "pdf_url": document.chemin_stockage,
            "id_doc": facture.id_doc
        }, status=status.HTTP_200_OK)

    except Exception as e:
        print(f"❌ Erreur récupération PDF facture: {e}")
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
