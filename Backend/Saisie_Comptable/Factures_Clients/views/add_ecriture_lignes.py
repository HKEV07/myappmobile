from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from core.models.models_tables import EcrituresComptables, LignesEcritures
from decimal import Decimal

@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def api_add_ligne_ecriture(request, facture_id):
    data = request.data

    try:
        ecriture = EcrituresComptables.objects.filter(facture_id=facture_id).first()
        if not ecriture:
            return Response(
                {"error": "Aucune écriture trouvée pour cette facture"},
                status=400
            )

        ecriture_id = ecriture.id
        lignes_creees = []

        # 🔹 Cas 1 : payload = ARRAY (multi TVA)
        if isinstance(data, list):
            for item in data:
                ligne = LignesEcritures.objects.create(
                    id_ecriture_id=ecriture_id,
                    compte_comptable=item.get("compte_comptable"),
                    libelle_ligne=item.get("libelle_ligne"),
                    debit=Decimal(item.get("debit", 0)),
                    credit=Decimal(item.get("credit", 0)),
                    tiers_id=item.get("tiers_id")
                )
                lignes_creees.append({
                    "id": ligne.id,
                    "compte_comptable": ligne.compte_comptable,
                    "libelle_ligne": ligne.libelle_ligne,
                    "debit": ligne.debit,
                    "credit": ligne.credit,
                    "tiers_id": ligne.tiers_id
                })

            return Response(
                {"message": "Lignes créées avec succès", "lignes": lignes_creees},
                status=201
            )

        # 🔹 Cas 2 : payload = OBJET (retenue, ligne simple)
        ligne = LignesEcritures.objects.create(
            id_ecriture_id=ecriture_id,
            compte_comptable=data.get("compte_comptable"),
            libelle_ligne=data.get("libelle_ligne"),
            debit=Decimal(data.get("debit", 0)),
            credit=Decimal(data.get("credit", 0)),
            tiers_id=data.get("tiers_id")
        )

        return Response(
            {
                "id": ligne.id,
                "id_ecriture": ligne.id_ecriture_id,
                "compte_comptable": ligne.compte_comptable,
                "libelle_ligne": ligne.libelle_ligne,
                "debit": ligne.debit,
                "credit": ligne.credit,
                "tiers_id": ligne.tiers_id
            },
            status=201
        )

    except Exception as e:
        return Response({"error": str(e)}, status=500)
