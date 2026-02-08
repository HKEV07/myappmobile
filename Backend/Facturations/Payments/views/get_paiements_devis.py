from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Sum
from django.utils import timezone

from core.models.models_tables import (
    PaiementsPlanifies,
    PaiementsEffectues,
    Devis
)


class GetPaiementsDevisAPIView(APIView):

    def get(self, request, devis_id):
        try:
            # 1️⃣ Vérifier si le devis existe
            if not Devis.objects.filter(id=devis_id).exists():
                return Response(
                    {"success": False, "error": "Devis introuvable"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # 2️⃣ Paiements Planifiés
            paiements_planifies = (
                PaiementsPlanifies.objects
                .filter(devis_id=devis_id, statut="planifie")
                .order_by("date_planifiee")
            )

            planifies_formatted = []
            for p in paiements_planifies:
                planifies_formatted.append({
                    "id": str(p.id),
                    "mode": p.mode_paiement,
                    "montant": float(p.montant),
                    "numeroPaiement": p.numero_paiement,
                    "justificatif": p.justificatif,
                    "notes": p.notes,
                    "date": p.date_planifiee.strftime("%Y-%m-%d") if p.date_planifiee else "",
                    "statut": p.statut,
                    "cheques": p.cheques or [],
                    "typePaiement": "planifie",
                    "date_creation": (
                        p.date_creation.strftime("%Y-%m-%d %H:%M:%S")
                        if p.date_creation else ""
                    ),
                })

            # 3️⃣ Paiements Effectués (avec paiement planifié relié)
            paiements_effectues = (
                PaiementsEffectues.objects
                .select_related("paiement_planifie")
                .filter(devis_id=devis_id)
                .order_by("-date_effectue")
            )

            effectues_formatted = []
            for e in paiements_effectues:
                effectues_formatted.append({
                    "id": str(e.id),
                    "mode": e.mode_paiement,
                    "montant": float(e.montant),
                    "numeroPaiement": e.numero_paiement,
                    "justificatif": e.justificatif,
                    "notes": e.notes,
                    "date": e.date_effectue.strftime("%Y-%m-%d") if e.date_effectue else "",
                    "statut": e.statut,
                    "cheques": e.cheques or [],
                    "typePaiement": "effectue",
                    "date_creation": (
                        e.date_creation.strftime("%Y-%m-%d %H:%M:%S")
                        if e.date_creation else ""
                    ),
                    "paiement_planifie_id": e.paiement_planifie.id if e.paiement_planifie else None,
                    "paiement_planifie_numero": (
                        e.paiement_planifie.numero_paiement
                        if e.paiement_planifie else None
                    ),
                })

            # 4️⃣ Totaux
            total_planifie = sum(p["montant"] for p in planifies_formatted)
            total_effectue = sum(e["montant"] for e in effectues_formatted)

            return Response({
                "success": True,
                "paiements_planifies": planifies_formatted,
                "paiements_effectues": effectues_formatted,
                "total_planifie": total_planifie,
                "total_effectue": total_effectue,
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print("❌ Erreur get_paiements_devis :", e)
            return Response(
                {"success": False, "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
