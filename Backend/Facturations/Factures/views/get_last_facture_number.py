from django.utils import timezone
from django.http import JsonResponse
from core.models.models_tables import FacturationFacture  # adapte le chemin
from Facturations.Factures.services.increment_facture_number import increment_facture_number  # ta fonction pour incrémenter le numéro

from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_last_facture_number(request):
    """
    Récupérer le dernier numéro de facture et suggérer le prochain
    """
    try:
        entreprise_id = request.GET.get('entreprise_id')
        if not entreprise_id:
            return JsonResponse({
                'success': False,
                'error': 'Le paramètre entreprise_id est requis'
            }, status=400)

        try:
            entreprise_id_int = int(entreprise_id)
        except ValueError:
            return JsonResponse({
                'success': False,
                'error': "L'entreprise_id doit être un nombre entier"
            }, status=400)

        # Récupérer la dernière facture pour cette entreprise
        last_facture = FacturationFacture.objects.filter(
            entreprise_0_id=entreprise_id_int
        ).order_by('-date_creation', '-id').first()

        if last_facture:
            last_number = last_facture.numero
            next_number = increment_facture_number(last_number)

            print(f"✅ Dernière facture: {last_number}")
            print(f"✅ Prochain numéro suggéré: {next_number}")

            return JsonResponse({
                "success": True,
                "hasFacture": True,
                "lastNumber": last_number,
                "nextNumber": next_number,
                "message": f"Dernier numéro: {last_number}, Prochain: {next_number}"
            }, status=200)
        else:
            # Première facture
            now = timezone.now()
            default_number = f"FT-{now.year}{now.month:02d}-001"

            print(f"📄 Aucune facture existante pour entreprise {entreprise_id_int}")
            print(f"📄 Numéro par défaut suggéré: {default_number}")

            return JsonResponse({
                "success": True,
                "hasFacture": False,
                "lastNumber": None,
                "nextNumber": default_number,
                "message": "Aucune facture existante, première facture"
            }, status=200)

    except Exception as e:
        print(f"❌ Erreur lors de la récupération du dernier numéro: {e}")
        import traceback; traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
