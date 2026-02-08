from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from core.models.models_tables import Devis
from Facturations.Payments.services.calculer_encaisse_devis import calculer_encaisse_devis


class UpdateEncaisseDevisAPIView(APIView):
    """
    Endpoint pour recalculer et mettre à jour l'encaisse d'un devis.
    Utilisé par le frontend après chaque opération de paiement.
    """

    def patch(self, request, devis_id):
        try:
            # Vérifier que le devis existe
            try:
                devis = Devis.objects.get(id=devis_id)
            except Devis.DoesNotExist:
                return Response(
                    {"success": False, "error": "Devis introuvable"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Recalculer l'encaisse totale
            total_encaisse = calculer_encaisse_devis(devis_id)

            # Mettre à jour le devis avec timezone aware
            devis.encaisse = total_encaisse
            devis.date_modification = timezone.now()
            
            # ⭐ S'assurer que date_creation est timezone-aware
            if devis.date_creation and timezone.is_naive(devis.date_creation):
                devis.date_creation = timezone.make_aware(devis.date_creation)
            
            devis.save(update_fields=["encaisse", "date_modification"])

            # Vérifier et mettre à jour le statut si nécessaire
            montant_total = float(devis.montant_ttc or 0)
            
            if total_encaisse >= montant_total and montant_total > 0:
                if devis.statut not in ["Payé", "Facturé"]:
                    devis.statut = "Payé"
                    devis.save(update_fields=["statut", "date_modification"])
            elif total_encaisse > 0:
                if devis.statut not in ["Partiellement payé", "Payé", "Facturé"]:
                    devis.statut = "Partiellement payé"
                    devis.save(update_fields=["statut", "date_modification"])

            return Response({
                "success": True,
                "encaisse": float(total_encaisse),
                "statut": devis.statut,
                "montant_total": montant_total,
                "message": f"Encaisse mise à jour : {total_encaisse}/{montant_total} MAD"
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(f"❌ Erreur lors de la mise à jour de l'encaisse : {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {"success": False, "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
