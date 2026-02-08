from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.views.decorators.csrf import csrf_protect
from Immobilisations.services import generate_amortissement_plan , update_immobilisations
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from django.http import JsonResponse

@api_view(['PUT'])
@authentication_classes([SessionAuthentication])  # Only session auth
@permission_classes([IsAuthenticated])
@csrf_protect
def update_immobilisation(request, immobilisation_id):
    """Route sécurisée pour mettre à jour une immobilisation existante"""
    try:
        data = request.data  # DRF way to parse JSON
        print(f"📥 Données reçues pour la mise à jour de l'immobilisation {immobilisation_id} : {data}")

        if not data:
            return JsonResponse({"error": "❌ Aucune donnée JSON reçue"}, status=400)

        # 🧩 Champs obligatoires
        required_fields = [
            "valeur_origine",
            "duree",
            "date_mise_en_service",
            "exercice_id",
            "methode"
        ]

        # Vérifie les champs manquants ou invalides
        missing = [f for f in required_fields if f not in data or data[f] in (None, "", [])]
        if missing:
            return JsonResponse(
                {"error": f"❌ Champs manquants ou invalides : {', '.join(missing)}"},
                status=400
            )

        data['id'] = immobilisation_id  # ajouter l'ID pour la mise à jour
        success = update_immobilisations(data)

        if success:
            # ⚙️ Génération du plan d'amortissement après mise à jour
            generate_amortissement_plan(
                immobilisation_id,
                data['valeur_origine'],
                data['duree'],
                data['date_mise_en_service'],
                data['exercice_id'],
                data['methode']
            )

            print(f"✅ Immobilisation {immobilisation_id} mise à jour avec succès")
            return JsonResponse({"message": "✅ Immobilisation mise à jour avec succès"}, status=200)
        else:
            return JsonResponse({"error": "❌ Échec de la mise à jour"}, status=500)

    except Exception as e:
        print(f"❌ Erreur dans la route /api/update_immobilisation/{immobilisation_id} : {e}")
        return JsonResponse(
            {"error": "Erreur lors de la mise à jour de l'immobilisation"},
            status=500
        )
