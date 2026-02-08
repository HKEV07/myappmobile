from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from core.models.models_tables import Fournisseurs
import json


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_fournisseurs(request):
    """Récupère la liste des fournisseurs pour une entreprise"""
    try:
        entreprise_id = request.GET.get("entreprise_id")
        
        if not entreprise_id:
            return JsonResponse({"error": "entreprise_id requis"}, status=400)

        # Récupérer tous les fournisseurs de l'entreprise
        fournisseurs = Fournisseurs.objects.filter(
            entreprise_id=entreprise_id
        ).values('id', 'nom', 'email', 'telephone', 'ville').order_by('nom')

        fournisseurs_list = list(fournisseurs)

        return JsonResponse({
            "success": True,
            "data": fournisseurs_list,
            "count": len(fournisseurs_list)
        }, status=200)

    except Exception as e:
        print(f"❌ Erreur get_fournisseurs: {e}")
        return JsonResponse({"error": str(e)}, status=500)
