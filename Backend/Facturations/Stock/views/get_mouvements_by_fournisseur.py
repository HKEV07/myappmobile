from django.http import JsonResponse
from django.db.models import F, Value, Subquery, OuterRef, CharField, Q
from django.db.models.functions import Concat
from core.models.models_tables import GsMouvementsStock, GsStock, Fournisseurs
from Utilisateurs.models import Users 
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from urllib.parse import unquote

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_mouvements_by_fournisseur(request, fournisseur_name):
    try:
        entreprise_id = request.GET.get("entreprise_id")

        if not entreprise_id:
            return JsonResponse({"error": "entreprise_id manquant"}, status=400)

        # Décoder le nom du fournisseur (au cas où il contient des caractères spéciaux)
        fournisseur_name = unquote(fournisseur_name)
        
        print(f"🔍 Recherche mouvements pour fournisseur: '{fournisseur_name}'")
        print(f"🏢 Entreprise ID: {entreprise_id}")

        # Subquery pour récupérer created_by_name
        user_fullname = Users.objects.filter(
            id=OuterRef("created_by")
        ).annotate(
            full_name=Concat(
                F("first_name"),
                Value(" "),
                F("last_name"),
                output_field=CharField(),
            )
        ).values("full_name")[:1]

        # Recherche flexible : on cherche dans fournisseur ET dans origine
        mouvements = (
            GsMouvementsStock.objects
            .filter(
                id_entreprise=entreprise_id,
                type_mouvement="Entrée",
            )
            .filter(
                Q(fournisseur__iexact=fournisseur_name) |  # Insensible à la casse
                Q(origine__icontains=fournisseur_name)  # Au cas où le nom est dans origine
            )
            .select_related("id_stock")
            .annotate(
                ref=F("id_stock__ref"),
                article=F("id_stock__nom"),
                created_by_name=Subquery(user_fullname),
            )
            .order_by("-date_mouvement", "-date_creation")
        )

        print(f"📊 Query SQL: {mouvements.query}")
        
        data = list(mouvements.values(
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
            "ref",
            "article",
            "created_by_name",
        ))

        print(f"✅ {len(data)} mouvements trouvés pour '{fournisseur_name}'")
        
        # Debug : afficher les fournisseurs distincts dans la base
        if len(data) == 0:
            fournisseurs_db = (
                GsMouvementsStock.objects
                .filter(id_entreprise=entreprise_id, type_mouvement="Entrée")
                .values_list("fournisseur", flat=True)
                .distinct()
            )
            print(f"⚠️ Fournisseurs disponibles dans la DB: {list(fournisseurs_db)}")

        return JsonResponse({"mouvements": data}, safe=False, status=200)

    except Exception as e:
        print(f"❌ Erreur get_mouvements_by_fournisseur: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)