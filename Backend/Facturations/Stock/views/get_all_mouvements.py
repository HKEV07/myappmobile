from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from django.db.models import Q, F
from core.models.models_tables import GsStock, GsMouvementsStock

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_all_mouvements(request):
    try:
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"error": "ID entreprise manquant"}, status=400)

        search = request.GET.get("search", "").strip()
        filter_type = request.GET.get("type", "").strip()
        filter_origine = request.GET.get("origine", "").strip()

        mouvements_qs = GsMouvementsStock.objects.filter(id_entreprise=entreprise_id).select_related("id_stock")

        # Recherche texte
        if search:
            mouvements_qs = mouvements_qs.filter(
                Q(id_stock__ref__icontains=search) |
                Q(id_stock__nom__icontains=search) |
                Q(document__icontains=search) |
                Q(commentaire__icontains=search) |
                Q(fournisseur__icontains=search) |
                Q(client__icontains=search)
            )

        # Filtrage type
        if filter_type in ["Entrée", "Sortie"]:
            mouvements_qs = mouvements_qs.filter(type_mouvement=filter_type)

        # Filtrage origine
        if filter_origine in ["Manuel", "Automatique"]:
            mouvements_qs = mouvements_qs.filter(origine=filter_origine)

        mouvements_qs = mouvements_qs.order_by("-date_mouvement", "-date_creation")

        mouvements = list(
            mouvements_qs.values(
                "id_mouvement",
                "type_mouvement",
                "quantite",
                "prix_unitaire",
                "montant",
                "document",
                "origine",
                "commentaire",
                "date_mouvement",
                "date_creation",
                "fournisseur",
                "client",
                "id_stock",
                "created_by",  # juste l'ID ici
                ref=F("id_stock__ref"),
                article=F("id_stock__nom"),
            )
        )


        stats = {
            "total": len(mouvements),
            "entrees": sum(1 for m in mouvements if m["type_mouvement"] == "Entrée"),
            "sorties": sum(1 for m in mouvements if m["type_mouvement"] == "Sortie"),
            "manuels": sum(1 for m in mouvements if m["origine"] == "Manuel"),
            "automatiques": sum(1 for m in mouvements if m["origine"] == "Automatique")
        }

        return JsonResponse({"mouvements": mouvements, "statistiques": stats}, status=200)

    except Exception as e:
        import traceback
        print(f"❌ Erreur get_all_mouvements: {e}")
        print(traceback.format_exc())
        return JsonResponse({"error": str(e)}, status=500)
