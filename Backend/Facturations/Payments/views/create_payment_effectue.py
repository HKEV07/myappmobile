from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from django.db import transaction
import random
from core.models.models_tables import PaiementsEffectues, PaiementsPlanifies, Devis
from Facturations.Payments.services.verify_and_update_devis import verifier_et_mettre_a_jour_statut_devis
from Facturations.Payments.services.calculer_encaisse_devis import calculer_encaisse_devis
from Facturations.Devis.services.consommer_reservations_devis import consommer_reservations_devis


class CreatePaiementEffectueAPIView(APIView):

    @transaction.atomic
    def post(self, request):
        data = request.data

        required_fields = ["devis_id", "mode", "montant", "date"]
        for f in required_fields:
            if f not in data:
                return Response(
                    {"success": False, "error": f"Champ manquant: {f}"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        devis_id = data["devis_id"]

        # Générer numéro paiement
        numero_paiement = f"E-{timezone.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

        try:
            devis = Devis.objects.get(id=devis_id)
        except Devis.DoesNotExist:
            return Response({"success": False, "error": "Devis introuvable"}, status=404)

        # Paiement planifié (optionnel)
        paiement_planifie = None
        if data.get("paiement_planifie_id"):
            try:
                paiement_planifie = PaiementsPlanifies.objects.get(id=data["paiement_planifie_id"])
            except PaiementsPlanifies.DoesNotExist:
                return Response({"success": False, "error": "Paiement planifié introuvable"}, status=404)

        # Enregistrer le paiement
        paiement = PaiementsEffectues.objects.create(
            paiement_planifie=paiement_planifie,
            devis=devis,
            mode_paiement=data["mode"],
            montant=data["montant"],
            numero_paiement=numero_paiement,
            justificatif=data.get("justificatif", ""),
            notes=data.get("notes", ""),
            date_effectue=data["date"],
            cheques=data.get("cheques", []),
            date_creation=timezone.now(),
            date_modification=timezone.now(),
        )

        # ⭐ Calcul de l'encaisse
        total_encaisse = calculer_encaisse_devis(devis.id)

        # ⭐ MISE À JOUR CRITIQUE : Sauvegarder l'encaisse dans la table Devis
        devis.encaisse = total_encaisse
        devis.date_modification = timezone.now()
        devis.save(update_fields=["encaisse", "date_modification"])

        # ⭐ Mise à jour automatique du statut + consommation stock
        montant_total = devis.montant_ttc
        statut_actuel = devis.statut

        statuts_consommation = ["Partiellement payé", "Payé", "Facturé"]

        if total_encaisse >= montant_total and statut_actuel not in statuts_consommation:
            user_id = request.data.get("user_id") or 81  # fallback

            succes = consommer_reservations_devis(devis.id, devis.entreprise_0_id, user_id)

            if succes:
                devis.statut = "Payé"
                devis.date_modification = timezone.now()
                devis.save(update_fields=["statut", "date_modification"])

        # Vérification finale du statut (recalcule et met à jour si nécessaire)
        verifier_et_mettre_a_jour_statut_devis(devis.id)

        # Recharger le devis pour récupérer les dernières valeurs
        devis.refresh_from_db()

        return Response({
            "success": True,
            "id": paiement.id,
            "numeroPaiement": paiement.numero_paiement,
            "encaisse": float(devis.encaisse or 0),
            "statut": devis.statut,
            "message": "Paiement effectué créé avec succès"
        }, status=201)
