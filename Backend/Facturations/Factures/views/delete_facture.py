from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import FacturationFacture
from Facturations.Factures.services.annuler_reservations_facture import annuler_reservations_facture  # ta fonction existante


@api_view(["DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def delete_facture(request, facture_id):
    """
    Supprimer une facture et ses réservations de stock si elle n'est pas payée
    """
    try:
        # 1️⃣ Récupérer la facture
        try:
            facture = FacturationFacture.objects.get(id=facture_id)
        except FacturationFacture.DoesNotExist:
            return Response({
                "success": False,
                "error": "Facture non trouvée"
            }, status=status.HTTP_404_NOT_FOUND)

        print(f"🗑️ Suppression de la facture {facture.numero} (ID: {facture.id}, Statut: {facture.statut})")

        # 2️⃣ Vérifier si la facture est payée
        if facture.statut == "Payée":
            return Response({
                "success": False,
                "error": "Impossible de supprimer une facture payée"
            }, status=status.HTTP_400_BAD_REQUEST)

        # 3️⃣ Annuler les réservations de stock
        reservations_annulees = annuler_reservations_facture(facture.id, facture.entreprise_0.id if facture.entreprise_0 else None)
        print(f"🔍 {reservations_annulees} réservation(s) annulée(s) pour la facture {facture.numero}")

        # 4️⃣ Supprimer la facture
        facture.delete()
        print(f"✅ Facture {facture.numero} supprimée avec succès")

        return Response({
            "success": True,
            "message": "Facture supprimée avec succès",
            "reservations_annulees": reservations_annulees
        }, status=status.HTTP_200_OK)

    except Exception as e:
        print(f"❌ Erreur lors de la suppression de la facture: {str(e)}")
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
