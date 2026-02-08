from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from core.models.models_tables import GsStock, GsReservationsStock


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def create_reservation(request):
    """
    Créer une réservation de stock pour un devis.
    """
    try:
        entreprise_id = request.GET.get("entreprise_id")
 # remplacer par votre façon de récupérer l'entreprise
        id_utilisateur = request.user.id

        if not entreprise_id:
            return Response({"error": "ID entreprise manquant"}, status=status.HTTP_400_BAD_REQUEST)

        data = request.data
        required_fields = ['id_stock', 'quantite_reservee', 'id_devis']
        for field in required_fields:
            if field not in data or data[field] in [None, ""]:
                return Response({"error": f"Le champ '{field}' est obligatoire"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            produit = GsStock.objects.get(id_stock=data['id_stock'], id_entreprise=entreprise_id)
        except GsStock.DoesNotExist:
            return Response({"error": "Produit non trouvé"}, status=status.HTTP_404_NOT_FOUND)

        quantite_demandee = float(data['quantite_reservee'])
        stock_actuel = produit.stock_actuel or 0
        stock_reserve = produit.stock_reserve or 0
        stock_disponible = stock_actuel - stock_reserve

        if stock_disponible < quantite_demandee:
            return Response({
                "error": f"Stock insuffisant. Disponible: {stock_disponible}, demandé: {quantite_demandee}"
            }, status=status.HTTP_400_BAD_REQUEST)

        # 🔒 Transaction atomique
        with transaction.atomic():
            reservation = GsReservationsStock.objects.create(
                id_stock=produit,
                id_devis=data['id_devis'],
                quantite_reservee=quantite_demandee,
                statut_reservation='reserve',
                id_entreprise=entreprise_id,
                created_by=id_utilisateur,
            )

            # Mettre à jour le stock réservé
            produit.stock_reserve = stock_reserve + quantite_demandee
            produit.save(update_fields=['stock_reserve'])

        return Response({
            "message": "Réservation créée avec succès",
            "id_reservation": reservation.id_reservation,
            "stock_reserve": produit.stock_reserve,
            "stock_disponible": stock_actuel - produit.stock_reserve
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        import traceback
        print(f"❌ Erreur create_reservation: {e}")
        print(traceback.format_exc())
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
