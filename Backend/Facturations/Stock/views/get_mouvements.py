from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from core.models.models_tables import GsMouvementsStock, GsStock
from Utilisateurs.models import Users


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_mouvements(request, id_stock):
    """Récupérer les mouvements d'un produit (version ORM sans JWT, entreprise_id en params)"""
    try:
        entreprise_id = request.GET.get("entreprise_id")

        if not entreprise_id:
            return JsonResponse({"error": "entreprise_id est requis"}, status=400)

        # Vérifier que le stock appartient à l'entreprise
        try:
            stock = GsStock.objects.get(id_stock=id_stock, id_entreprise=entreprise_id)
        except GsStock.DoesNotExist:
            return JsonResponse({"error": "Produit introuvable pour cette entreprise"}, status=404)

        # Récupérer les mouvements
        mouvements = (
            GsMouvementsStock.objects
            .filter(id_stock=id_stock, id_entreprise=entreprise_id)
            .order_by("-date_mouvement", "-date_creation")
        )

        result = []

        for m in mouvements:

            # Récupérer user créé par
            user = None
            if m.created_by:
                user = Users.objects.filter(id=m.created_by).first()

            created_by_name = None
            if user:
                created_by_name = f"{user.first_name or ''} {user.last_name or ''}".strip()

            result.append({
                "id_mouvement": m.id_mouvement,
                "type_mouvement": m.type_mouvement,
                "quantite": m.quantite,
                "prix_unitaire": float(m.prix_unitaire) if m.prix_unitaire else 0,
                "montant": float(m.montant) if m.montant else 0,
                "document": m.document,
                "origine": m.origine,
                "commentaire": m.commentaire,
                "date_mouvement": m.date_mouvement.strftime("%Y-%m-%d") if m.date_mouvement else None,
                "date_creation": m.date_creation.strftime("%Y-%m-%d %H:%M:%S") if m.date_creation else None,
                "fournisseur": m.fournisseur,
                "client": m.client,

                # Champs du produit (JOIN)
                "ref": stock.ref,
                "article": stock.nom,

                # User
                "created_by_name": created_by_name,
            })

        return JsonResponse({"mouvements": result}, status=200)

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return JsonResponse({"error": str(e)}, status=500)


