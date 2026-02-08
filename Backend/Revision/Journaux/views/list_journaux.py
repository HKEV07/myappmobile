"""
Endpoint pour lister tous les journaux comptables par entreprise
"""
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect

from core.models.models_tables import JournauxComptables
from Entreprises.models import Entreprises
from Revision.Journaux.serializers import JournalSerializer


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def list_journaux(request):
    """
    Liste tous les journaux comptables pour une entreprise donnée.
    
    Query params:
    - entreprise_id: ID de l'entreprise (obligatoire)
    
    Returns:
    - List[dict]: Liste des journaux avec tous les champs
    """
    try:
        entreprise_id = request.GET.get("entreprise_id")
        
        if not entreprise_id:
            return Response({
                "error": "Paramètre 'entreprise_id' requis"
            }, status=400)
        
        # Vérifier que l'entreprise existe
        try:
            entreprise = Entreprises.objects.get(pk=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({
                "error": f"Entreprise avec l'ID {entreprise_id} non trouvée"
            }, status=404)
        
        # Récupérer les journaux pour cette entreprise
        journaux = JournauxComptables.objects.filter(
            entreprise_id=entreprise_id
        ).order_by('code')
        
        # Sérialiser les données
        serializer = JournalSerializer(journaux, many=True)
        
        return Response(serializer.data, status=200)
    
    except Exception as e:
        return Response({
            "error": f"Erreur lors de la récupération des journaux: {str(e)}"
        }, status=500)
