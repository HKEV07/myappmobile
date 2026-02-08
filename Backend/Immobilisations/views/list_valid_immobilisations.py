from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.views.decorators.csrf import csrf_protect
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from django.http import JsonResponse
from Immobilisations.services import get_immobilisations_valides

@api_view(['GET'])
@authentication_classes([SessionAuthentication])  # Only use session auth
@permission_classes([IsAuthenticated])
@csrf_protect
def immobilisations_valides(request):
    entreprise_id = request.GET.get('entreprise_id')  # use request.GET in Django

    if not entreprise_id:
        return JsonResponse({"error": "entreprise_id is required"}, status=400)

    try:
        data = get_immobilisations_valides(entreprise_id)
        print("✅ Immobilisations valides :", data)
        return JsonResponse(data, safe=False, status=200)

    except Exception as e:
        print(f"❌ Erreur dans /api/immobilisations_valides : {e}")
        return JsonResponse({"error": "Erreur lors de la récupération des immobilisations valides"}, status=500)
