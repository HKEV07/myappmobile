from django.http import JsonResponse
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from core.models.models_tables import ClientFournisseur
from Entreprises.models import Entreprises

@api_view(['PUT'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def update_fournisseur(request, fournisseur_id):
    try:
        data = request.data

        # entreprise_id peut venir des params GET ou du body
        entreprise_id = request.GET.get("entreprise_id") or data.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({"error": "entreprise_id manquant"}, status=400)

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

        # Vérifier que le fournisseur existe pour cette entreprise
        try:
            fournisseur = ClientFournisseur.objects.get(id=fournisseur_id, entreprise=entreprise)
        except ClientFournisseur.DoesNotExist:
            return JsonResponse({"error": "Fournisseur non trouvé"}, status=404)

        # Mise à jour
        fournisseur.nom = nom
        fournisseur.ice = ice
        fournisseur.adresse = adresse
        fournisseur.telephone = telephone
        fournisseur.email = email
        fournisseur.type = type_cf
        fournisseur.save()

        return JsonResponse({
            "id": fournisseur.id,
            "nom": fournisseur.nom,
            "ice": fournisseur.ice,
            "adresse": fournisseur.adresse,
            "telephone": fournisseur.telephone,
            "email": fournisseur.email,
            "type": fournisseur.type,
            "entreprise_id": entreprise_id
        }, status=200)

    except Exception as e:
        print(f"❌ Erreur update_fournisseur: {str(e)}")
        return JsonResponse({"error": str(e)}, status=500)
