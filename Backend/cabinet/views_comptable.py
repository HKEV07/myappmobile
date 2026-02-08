"""
API pour récupérer les infos du comptable assigné à une entreprise
"""
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect

from cabinet.models import Cabinet, DossierClient
from Entreprises.models import Entreprises


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_comptable_info(request):
    """
    Récupère les infos du comptable assigné à une entreprise
    """
    try:
        entreprise_id = request.query_params.get('entreprise_id')
        
        if not entreprise_id:
            return Response(
                {"error": "entreprise_id est requis"},
                status=400
            )
        
        # Récupérer le dossier client
        dossier = DossierClient.objects.filter(entreprise_id=entreprise_id).first()
        
        if not dossier or not dossier.cabinet:
            return Response({
                "has_cabinet": False,
                "message": "Aucun comptable assigné à votre entreprise"
            })
        
        # Récupérer le cabinet
        cabinet = dossier.cabinet
        
        # Récupérer le responsable (comptable assigné)
        responsable = dossier.responsable
        
        cabinet_data = {
            "has_cabinet": True,
            "cabinet": {
                "id": cabinet.id,
                "nom": cabinet.nom,
                "email": cabinet.email,
                "telephone": cabinet.telephone,
                "adresse": cabinet.adresse,
                "ville": cabinet.ville,
                "code_postal": cabinet.code_postal,
                "pays": cabinet.pays,
                "logo": str(cabinet.logo) if cabinet.logo else None,
                "actif": cabinet.actif,
                "date_creation": cabinet.date_creation.isoformat() if cabinet.date_creation else None
            },
            "responsable": {
                "id": responsable.id if responsable else None,
                "first_name": responsable.first_name if responsable else None,
                "last_name": responsable.last_name if responsable else None,
                "email": responsable.email if responsable else None,
                "phone": responsable.phone if responsable else None,
            } if responsable else None
        }
        
        return Response(cabinet_data)
        
    except Exception as e:
        print(f"❌ Erreur get_comptable_info: {e}")
        return Response(
            {"error": str(e)},
            status=500
        )
