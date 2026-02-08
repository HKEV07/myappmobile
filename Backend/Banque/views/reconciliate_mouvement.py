"""
Endpoint pour la réconciliation multi-factures d'un mouvement bancaire
avec logique automatique de statut selon les montants
"""
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from decimal import Decimal
from datetime import datetime

from core.models.models_tables import (
    MouvementsBancaires,
    Factures,
    PaiementsFactures,
)


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@transaction.atomic
def reconciliate_mouvement(request):
    """
    Réconcilie un mouvement bancaire avec une ou plusieurs factures.
    
    Logique:
    1) Montant transaction = Montant total factures: facture "payée" + mouvement "justifiée"
    2) Montant transaction > Montant total factures: facture "payée" + mouvement "partiellement justifiée"
    3) Montant transaction < Montant total factures: facture "partiellement payée" + mouvement "justifiée"
    
    Request body:
    {
        "mouvement_id": int,
        "factures": [
            {
                "facture_id": int,
                "montant_paye": decimal  # Montant lié à cette facture
            },
            ...
        ],
        "entreprise_id": int
    }
    """
    try:
        data = request.data
        mouvement_id = data.get("mouvement_id")
        factures_data = data.get("factures", [])
        entreprise_id = data.get("entreprise_id")

        # Validation
        if not mouvement_id or not factures_data:
            return Response({
                "success": False,
                "error": "mouvement_id et factures sont requis"
            }, status=status.HTTP_400_BAD_REQUEST)

        # Récupérer le mouvement
        mouvement = MouvementsBancaires.objects.filter(
            id=mouvement_id
        ).first()

        if not mouvement:
            return Response({
                "success": False,
                "error": f"Mouvement {mouvement_id} non trouvé"
            }, status=status.HTTP_404_NOT_FOUND)

        montant_mouvement = Decimal(str(mouvement.montant or 0))
        total_montant_factures = Decimal('0')
        montant_total_paye = Decimal('0')

        # Traiter chaque facture
        for facture_data in factures_data:
            facture_id = facture_data.get("facture_id")
            montant_paye = Decimal(str(facture_data.get("montant_paye", 0)))

            if not facture_id:
                continue

            # Récupérer la facture
            facture = Factures.objects.filter(
                id=facture_id,
                entreprise_id=entreprise_id
            ).first()

            if not facture:
                print(f"⚠️ Facture {facture_id} non trouvée")
                continue

            total_montant_factures += Decimal(str(facture.montant_ttc or 0))
            montant_total_paye += montant_paye

            # Créer ou mettre à jour le lien PaiementsFactures
            paiement_lien, created = PaiementsFactures.objects.update_or_create(
                facture_id=facture_id,
                mouvement_bancaire_id=mouvement_id,
                defaults={
                    "montant_paye": montant_paye,
                    "date_paiement": mouvement.date_operation,
                    "mode_paiement": "Virement"  # Par défaut
                }
            )

            print(f"{'✅ Créé' if created else '🔄 Mis à jour'} lien: Facture {facture_id} <- Mouvement {mouvement_id} ({montant_paye} MAD)")

            # --- DÉTERMINER LE STATUT DE LA FACTURE ---
            if montant_paye >= Decimal(str(facture.montant_ttc or 0)):
                nouveau_statut_facture = "Payée"
            else:
                nouveau_statut_facture = "Partiellement payée"

            # Mettre à jour la facture
            facture.statut_paiement = nouveau_statut_facture
            facture.save(update_fields=["statut_paiement"])
            print(f"💾 Facture {facture_id} -> statut: {nouveau_statut_facture}")

        # --- DÉTERMINER LE STATUT DU MOUVEMENT ---
        # Comparer le total payé avec le montant du mouvement
        if montant_total_paye >= montant_mouvement:
            # Cas 1 & 2: Transaction ≤ Total factures
            nouveau_statut_mouvement = "Done"  # "justifiée"
            raison = "Montant payé >= montant mouvement"
        elif montant_total_paye > Decimal('0'):
            # Cas 3: Transaction > Total factures
            nouveau_statut_mouvement = "Partiellement Justifiée"
            raison = "Montant payé < montant mouvement"
        else:
            nouveau_statut_mouvement = "À valider"
            raison = "Aucun montant payé"

        # Mettre à jour le mouvement
        mouvement.statut_validation = nouveau_statut_mouvement
        mouvement.statut_rapprochement = nouveau_statut_mouvement
        mouvement.save(update_fields=["statut_validation", "statut_rapprochement"])
        print(f"💾 Mouvement {mouvement_id} -> statut: {nouveau_statut_mouvement} ({raison})")

        return Response({
            "success": True,
            "message": "Réconciliation effectuée avec succès",
            "mouvement": {
                "id": mouvement_id,
                "montant": float(montant_mouvement),
                "statut": nouveau_statut_mouvement,
                "raison": raison
            },
            "reconciliation": {
                "montant_total_paye": float(montant_total_paye),
                "montant_total_factures": float(total_montant_factures),
                "nombre_factures": len(factures_data)
            }
        }, status=status.HTTP_200_OK)

    except Exception as e:
        print(f"❌ Erreur reconciliate_mouvement: {str(e)}")
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
