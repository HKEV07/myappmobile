from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.db.models import Q
from core.models.models_tables import GsStock


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_produits(request):
    """
    Récupérer tous les produits d'une entreprise + recherche.
    """
    try:
        print("🔹 Début de get_produits")

        entreprise_id = request.GET.get('entreprise_id')
        print(f"🔒 Entreprise ID from token: {entreprise_id}")
        if not entreprise_id:
            return Response({"error": "ID entreprise non trouvé dans le token"}, status=400)
        # ----------- 🔎 Recherche ----------- #
        search = request.GET.get("search", "")
        print(f"🔹 Paramètre search: {search}")
        produits_qs = GsStock.objects.filter(id_entreprise=entreprise_id)
        if search:
            produits_qs = produits_qs.filter(
                Q(ref__icontains=search) |
                Q(nom__icontains=search) |
                Q(type__icontains=search) |
                Q(categorie__icontains=search)
            )
        produits_qs = produits_qs.order_by("-date_creation")
        # ----------- 📦 Transformation JSON ----------- #
        produits_list = []
        for p in produits_qs:
            produits_list.append({
                "id_stock": p.id_stock,
                "ref": p.ref,
                "nom": p.nom,
                "type": p.type,
                "categorie": p.categorie,
                "prix_achat_moyen": float(p.prix_achat_moyen or 0),
                "prix_vente_moyen": float(p.prix_vente_moyen or 0),
                "tva": float(p.tva or 0),
                "stock_actuel": p.stock_actuel or 0,
                "stock_reserve": float(p.stock_reserve or 0),
                "stock_optimal": p.stock_optimal,
                "stock_limite": p.stock_limite,
                "actif": p.actif,
                "date_creation": p.date_creation.strftime('%Y-%m-%d %H:%M:%S') if p.date_creation else None,
                "date_modification": p.date_modification.strftime('%Y-%m-%d %H:%M:%S') if p.date_modification else None,
            })

        return Response({"produits": produits_list}, status=200)

    except Exception as e:
        print(f"❌ Erreur get_produits: {e}")
        import traceback
        print(traceback.format_exc())
        return Response({"error": str(e)}, status=500)
