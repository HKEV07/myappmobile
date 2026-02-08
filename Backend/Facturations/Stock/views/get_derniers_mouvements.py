from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from core.models.models_tables import GsMouvementsStock, GsStock

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_derniers_mouvements(request):
    """Récupère les derniers mouvements de stock de l'entreprise"""

    try:
        # 1️⃣ Récupérer l'entreprise_id depuis les paramètres
        entreprise_id = request.query_params.get("entreprise_id")
        if not entreprise_id:
            return Response(
                {"error": "entreprise_id est requis"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 2️⃣ Récupérer le nombre souhaité (default = 4)
        limit = request.query_params.get("limit", 4)
        try:
            limit = int(limit)
        except ValueError:
            return Response({"error": "limit doit être un entier"}, status=400)

        # 3️⃣ ORM équivalent au SQL + JOIN correct
        mouvements = (
            GsMouvementsStock.objects
            .filter(id_entreprise=entreprise_id)
            .select_related("id_stock")  # le champ ForeignKey réel
            .order_by("-date_mouvement", "-date_creation")[:limit]
        )

        # 4️⃣ Formatage du résultat
        mouvements_data = []
        for m in mouvements:
            mouvements_data.append({
                "id_mouvement": m.id_mouvement,
                "type_mouvement": m.type_mouvement,
                "quantite": m.quantite,
                "prix_unitaire": m.prix_unitaire,
                "montant": m.montant,
                "date_mouvement": m.date_mouvement.strftime("%Y-%m-%d %H:%M:%S") if m.date_mouvement else None,
                "ref": m.id_stock.ref if m.id_stock else None,
                "article": m.id_stock.nom if m.id_stock else None
            })

        return Response({"mouvements": mouvements_data}, status=200)

    except Exception as e:
        print("❌ Erreur get_derniers_mouvements:", e)
        return Response({"error": str(e)}, status=500)
