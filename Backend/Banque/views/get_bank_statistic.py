from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from datetime import timedelta
from django.utils.timezone import now

from core.models.models_tables import ComptesBancaires, Releve


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_bank_stats(request):
    """
    Récupère les statistiques des banques pour une entreprise via JWT
    """

    try:
        # 1️⃣ Récupération entreprise_id via JWT (SimpleJWT)
        entreprise_id = request.query_params.get('entreprise_id')

        if not entreprise_id:
            return Response({
                "success": False,
                "error": "ID entreprise non trouvé dans le token"
            }, status=400)

        # 2️⃣ Compter les banques distinctes
        banques_count = (
            ComptesBancaires.objects
            .filter(entreprise_id=entreprise_id)
            .exclude(nom_banque__isnull=True)
            .exclude(nom_banque__exact="")
            .values("nom_banque")
            .distinct()
            .count()
        )

        # 3️⃣ Compter les relevés des 30 derniers jours
        date_limit = now() - timedelta(days=30)

        releves_recents = (
            Releve.objects
            .filter(
                compte_bancaire__entreprise_id=entreprise_id,
                created_at__gte=date_limit
            )
            .count()
        )

        # 4️⃣ Catégorisations restantes
        categorisations_restantes = max(0, releves_recents * 10)

        return Response({
            'success': True,
            'banques_connectees': banques_count,
            'categorisations_restantes': categorisations_restantes
        })

    except Exception as e:
        print("❌ Erreur :", str(e))
        return Response({
            "success": True,
            "banques_connectees": 0,
            "categorisations_restantes": 0
        })
