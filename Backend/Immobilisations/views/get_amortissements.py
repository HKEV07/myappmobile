from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse
from Immobilisations.services import get_amortissement_by_immobilisation

@api_view(['GET'])
@authentication_classes([SessionAuthentication])  # Only use session auth
@permission_classes([IsAuthenticated])
@csrf_protect
def get_amortissement(request, immobilisation_id):
    try:
        amortissements = get_amortissement_by_immobilisation(immobilisation_id)
        amortissement_list = []

        for row in amortissements:
            amortissement_dict = {
                "id": row["id"],
                "immobilisation_id": immobilisation_id,
                "date_echeance": row["date_echeance"].isoformat() if row["date_echeance"] else None,
                "montant": float(row["montant"]) if row["montant"] is not None else None,
                "cumule": float(row["cumule"]) if row["cumule"] is not None else None,
                "valeur_nette": float(row["valeur_nette"]) if row["valeur_nette"] is not None else None,
                "exercice_id": row["exercice_id"],
                "statut": row["statut"]
            }
            amortissement_list.append(amortissement_dict)

        return JsonResponse(amortissement_list, safe=False, status=200)

    except Exception as e:
        print(f"❌ Erreur dans la route /api/amortissement/<id> : {e}")
        return JsonResponse({"error": "Erreur lors de la récupération du plan d'amortissement"}, status=500)
