from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from django.db import transaction
import random

from core.models.models_tables import PaiementsPlanifies, PaiementsEffectues, Devis
from Facturations.Payments.services.calculer_encaisse_devis import calculer_encaisse_devis
from Facturations.Payments.services.verify_and_update_devis import verifier_et_mettre_a_jour_statut_devis


class MarquerPaiementEffectueAPIView(APIView):

    @transaction.atomic
    def post(self, request, paiement_id):

        # 1️⃣ Récupérer le paiement planifié
        try:
            paiement_planifie = PaiementsPlanifies.objects.get(
                id=paiement_id,
                statut="planifie"
            )
        except PaiementsPlanifies.DoesNotExist:
            return Response(
                {"success": False, "error": "Paiement planifié non trouvé ou déjà effectué"},
                status=status.HTTP_404_NOT_FOUND
            )

        devis = paiement_planifie.devis

        # 2️⃣ Générer un numéro unique
        numero_paiement_effectue = f"E-{timezone.now().strftime('%Y%m%d')}-{random.randint(1000,9999)}"

        # 3️⃣ Créer le paiement effectué en copiant les données du paiement planifié
        paiement_effectue = PaiementsEffectues.objects.create(
            paiement_planifie=paiement_planifie,
            devis=devis,
            mode_paiement=paiement_planifie.mode_paiement,
            montant=paiement_planifie.montant,
            numero_paiement=numero_paiement_effectue,
            justificatif=paiement_planifie.justificatif,
            notes=paiement_planifie.notes,
            date_effectue=timezone.now().date(),
            cheques=paiement_planifie.cheques,
            date_creation=timezone.now(),
            date_modification=timezone.now()
        )

        # 4️⃣ Mettre à jour le statut du paiement planifié
        paiement_planifie.statut = "effectue"
        paiement_planifie.date_modification = timezone.now()
        paiement_planifie.save()

        # 5️⃣ Calculer l'encaisse
        total_encaisse = calculer_encaisse_devis(devis.id)

        # 6️⃣ Mise à jour automatique du statut du devis
        verifier_et_mettre_a_jour_statut_devis(devis.id)

        return Response({
            "success": True,
            "id": paiement_effectue.id,
            "numeroPaiement": paiement_effectue.numero_paiement,
            "encaisse": total_encaisse,
            "message": "Paiement marqué comme effectué avec succès"
        }, status=status.HTTP_200_OK)
