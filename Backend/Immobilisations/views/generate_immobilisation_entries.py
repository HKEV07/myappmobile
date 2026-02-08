from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_protect
from Immobilisations.services import insert_ecritures_annuelles

@api_view(['POST'])
@authentication_classes([SessionAuthentication])  # Only session auth
@permission_classes([IsAuthenticated])
@csrf_protect
def generer_ecritures_annuelles(request):
    """Route sécurisée pour générer les écritures annuelles d'immobilisations"""
    try:
        data = request.data  # DRF handles JSON parsing
        print("📥 Données reçues pour la génération des écritures :", data)

        ids = data.get("ids")

        if not ids or not isinstance(ids, list):
            return JsonResponse({"error": "Liste d'IDs manquante ou invalide"}, status=400)

        all_results = []

        for immo_id in ids:
            try:
                results = insert_ecritures_annuelles(immo_id)
                all_results.append({
                    "id": immo_id,
                    "success": True,
                    "message": f"{len(results)} écritures créées",
                    "details": results
                })
            except ValueError as ve:
                all_results.append({
                    "id": immo_id,
                    "success": False,
                    "error": str(ve)
                })
            except Exception as e:
                print(f"❌ Erreur pour l'immobilisation {immo_id}:", str(e))
                all_results.append({
                    "id": immo_id,
                    "success": False,
                    "error": "Erreur serveur"
                })

        created = [r for r in all_results if r["success"]]
        failed = [r for r in all_results if not r["success"]]

        return JsonResponse({
            "message": f"✅ {len(created)} écritures générées, ❌ {len(failed)} erreurs.",
            "results": all_results
        }, status=201, safe=False)

    except Exception as e:
        print("❌ Erreur générale :", str(e))
        return JsonResponse({
            "error": "Erreur serveur",
            "details": str(e)
        }, status=500)
