from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from Revision.Journaux.models import JournauxComptables
from core.models.models_tables import EcrituresComptables

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_journaux(request):
    try:
        entreprise_id = request.GET.get('entreprise_id')
        print(f"📥 entreprise_id reçu: {entreprise_id}")

        # 🔐 STRICT FILTER: Only journaux belonging to this enterprise
        journaux = (
            JournauxComptables.objects
            .filter(entreprise_id=entreprise_id)
            .order_by("code")
            .distinct()
        )
        
        result = []
        for journal in journaux:
            # Compter les écritures distinctes pour ce journal
            total_ecritures = EcrituresComptables.objects.filter(
                journal_id=journal.id_journal
            ).values('id').distinct().count()
            
            result.append({
                'id_journal': journal.id_journal,
                'code': journal.code,
                'libelle': journal.libelle,
                'type_journal': journal.type_journal,
                'total_ecritures': total_ecritures
            })

        return Response(result, status=200)

    except Exception as e:
        print(f"❌ Erreur GET journaux : {e}")
        return Response({"error": str(e)}, status=500)
