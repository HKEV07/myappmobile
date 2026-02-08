from django.http import JsonResponse
import json
from core.models.models_tables import ClientFournisseur
from Entreprises.models import Entreprises
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication

@api_view(['POST'])  
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def create_fournisseur(request):
    try:
        if request.method != "POST":
            return JsonResponse({"error": "Méthode non autorisée"}, status=405)

        data = request.data

        entreprise_id = request.GET.get("entreprise_id")
        nom = data.get("nom")
        ice = data.get("ice")
        adresse = data.get("adresse")
        telephone = data.get("telephone")
        email = data.get("email")
        type_cf = data.get("type")

        if not nom:
            return JsonResponse({"error": "Le nom du fournisseur est requis"}, status=400)

        # Vérifier l'entreprise
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return JsonResponse({"error": "Entreprise introuvable"}, status=404)

        # Vérifier si le fournisseur existe déjà
        exists = ClientFournisseur.objects.filter(
            entreprise=entreprise,
            nom__iexact=nom
        ).exists()

        if exists:
            return JsonResponse({"error": "Ce fournisseur existe déjà !"}, status=409)

        # Création
        fournisseur = ClientFournisseur.objects.create(
            entreprise=entreprise,
            nom=nom,
            ice=ice,
            adresse=adresse,
            telephone=telephone,
            email=email,
            type=type_cf
        )

        return JsonResponse({
            "id": fournisseur.id,
            "nom": nom,
            "ice": ice,
            "adresse": adresse,
            "telephone": telephone,
            "email": email,
            "type": type_cf,
            "entreprise_id": entreprise_id
        }, status=201)

    except Exception as e:
        print("❌ Erreur create_fournisseur:", e)
        return JsonResponse({"error": str(e)}, status=500)
