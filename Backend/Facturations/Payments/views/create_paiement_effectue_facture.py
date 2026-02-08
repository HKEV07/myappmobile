import random
from datetime import datetime
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import FacturationFacture, PaiementsEffectuesFacture, PaiementsPlanifiesFacture
from ..serializers import PaiementPlanifieFactureSerializer

from Facturations.Payments.services.consommer_stock_reserve_facture import consommer_stock_reserve_facture
from Facturations.Payments.services.verifier_et_mettre_a_jour_facture import verifier_et_mettre_a_jour_facture

class CreatePaiementEffectueFacture(APIView):

    def post(self, request):
        # Validate body
        serializer = PaiementPlanifieFactureSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"success": False, "error": serializer.errors}, status=400)

        data = serializer.validated_data
        facture_numero = data["facture_numero"]
        entreprise_id = request.query_params.get('entreprise_id')
        

        # --- Verify that the facture exists and belongs to enterprise ---
        facture = (
            FacturationFacture.objects
            .filter(numero=facture_numero, entreprise_0_id=entreprise_id)
            .first()
        )

        if not facture:
            return Response({
                "success": False,
                "error": "Facture non trouvée ou n'appartient pas à votre entreprise"
            }, status=404)

        # Generate unique payment number
        numero_paiement = f"E-FAC-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

        paiement_planifie_id = data.get("paiement_planifie_id")
        planned_payment = None

        if paiement_planifie_id:
            planned_payment = PaiementsPlanifiesFacture.objects.filter(
                id=paiement_planifie_id,
                facture_numero=facture_numero,
                entreprise_id=entreprise_id
            ).first()

        try:
            with transaction.atomic():

                paiement = PaiementsEffectuesFacture.objects.create(
                    paiement_planifie=planned_payment,
                    facture_numero=facture_numero,
                    mode_paiement=data["mode"],
                    montant=data["montant"],
                    numero_paiement=numero_paiement,
                    justificatif=data.get("justificatif", ""),
                    notes=data.get("notes", f"Paiement pour facture {facture_numero}"),
                    date_effectue=data["date"],
                    cheques=data.get("cheques", []),
                    entreprise_id=entreprise_id,
                )

                print(f"✅ Paiement effectué créé: ID={paiement.id}, Num={numero_paiement}")

                # ⭐ CONSUME RESERVED STOCK
                consommer_stock_reserve_facture(
                    facture_numero=facture_numero,
                    montant_paye=float(data["montant"])
                )

                # ⭐ UPDATE FACTURE STATUS
                verifier_et_mettre_a_jour_facture(facture_numero)

                return Response({
                    "success": True,
                    "id": paiement.id,
                    "numeroPaiement": numero_paiement,
                    "message": "Paiement effectué créé avec succès"
                }, status=201)

        except Exception as e:
            print(f"❌ Erreur: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=500)
