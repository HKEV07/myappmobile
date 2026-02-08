# views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import (
    PaiementsFactures,
    MouvementsBancaires,
    EcrituresComptables,
    LignesEcritures,
)

class FactureDetailsAPIView(APIView):
    def get(self, request, facture_id):
        # Paiements + mouvements bancaires liés à la facture
        paiements = (
            PaiementsFactures.objects
            .filter(facture_id=facture_id)
            .select_related("mouvement_bancaire")
        )

        mouvements = []
        for p in paiements:
            mb = p.mouvement_bancaire
            if mb:
                mouvements.append({
                    "mouvement_id": mb.id,
                    "categorie": mb.categorie,
                    "montant": mb.montant,
                    "sens": mb.sens,
                    "date_operation": mb.date_operation,
                })

        # Écritures comptables liées à la facture
        ecritures = (
            EcrituresComptables.objects
            .filter(facture_id=facture_id)
            .select_related("mouvement")
        )

        ecritures_data = []
        for e in ecritures:
            lignes = (
                LignesEcritures.objects
                .filter(id_ecriture=e.id)
                .values(
                    "id",
                    "compte_comptable",
                    "libelle_ligne",
                    "debit",
                    "credit",
                    "tiers_id",
                )
            )

            ecritures_data.append({
                "ecriture_id": e.id,
                "date_ecriture": e.date_ecriture,
                "libelle": e.libelle,
                "reference": e.reference,
                "mouvement_id": e.mouvement_id,
                "lignes": list(lignes),
            })

        return Response({
            "facture_id": facture_id,
            "mouvements_bancaires": mouvements,
            "ecritures_comptables": ecritures_data,
        }, status=status.HTTP_200_OK)
