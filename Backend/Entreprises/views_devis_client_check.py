"""
Endpoint pour vérifier les devis en cours pour une entreprise
"""
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.db.models import Q
from core.models.models_tables import Devis
from Entreprises.models import Entreprises


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_devis_in_progress(request):
    """
    Récupère tous les devis en cours (Brouillon ou Réponse en attente) pour une entreprise
    Endpoint: GET /api/devis-in-progress/?entreprise_id={id}
    
    Retourne:
    {
        "devis": [
            {
                "id": 123,
                "numero": "DEV20260001",
                "statut": "Brouillon",
                "client_name": "Cabinet XYZ",
                "client_telephone": "+212...",
                "date_creation": "2026-01-21T10:00:00Z"
            }
        ]
    }
    """
    try:
        entreprise_id = request.query_params.get('entreprise_id')
        
        print(f"\n{'='*60}")
        print(f"📋 GET_DEVIS_IN_PROGRESS - Entreprise ID: {entreprise_id}")
        
        if not entreprise_id:
            print(f"❌ Paramètre entreprise_id manquant")
            return Response(
                {"error": "entreprise_id est requis"},
                status=400
            )
        
        # Vérifier que l'entreprise existe
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
            print(f"✅ Entreprise trouvée: {entreprise.nom}")
        except Entreprises.DoesNotExist:
            print(f"❌ Entreprise {entreprise_id} non trouvée")
            return Response(
                {"error": "Entreprise non trouvée"},
                status=404
            )
        
        # 🔥 FIX: Récupérer les devis en cours (QuerySet)
        devis_queryset = Devis.objects.filter(
            entreprise_0=entreprise,
            statut__in=['Brouillon', 'Réponse en attente']
        ).order_by('-date')  # 🔥 CORRECTION: utiliser 'date' au lieu de 'date_creation'
        
        print(f"📊 Nombre de devis en cours: {devis_queryset.count()}")
        
        # 🔥 FIX: Construire la liste manuellement pour éviter les erreurs
        devis_data = []
        for devis in devis_queryset:
            # Extraire les infos du cabinet depuis le champ JSON 'items'
            items = devis.items if devis.items else {}
            
            # 🔥 GESTION DES DEUX FORMATS: liste ou dictionnaire
            cabinet_info = {}
            comptable_google_id = ''
            
            if isinstance(items, dict):
                # Format dictionnaire (nouveau format)
                cabinet_info = items.get('cabinet_info', {})
                comptable_google_id = items.get('comptable_google_id', '')
            elif isinstance(items, list):
                # Format liste (ancien format) - chercher dans les éléments
                for item in items:
                    if isinstance(item, dict):
                        # Extraire les infos si présentes dans un élément de la liste
                        if 'cabinet_info' in item:
                            cabinet_info = item.get('cabinet_info', {})
                        if 'comptable_google_id' in item:
                            comptable_google_id = item.get('comptable_google_id', '')
            
            devis_item = {
                "id": devis.id,
                "numero": devis.numero,
                "statut": devis.statut,
                "client_name": devis.client_name or "",
                "client_telephone": devis.client_telephone or "",
                "client_address": devis.client_address or "",
                # 🔥 CORRECTION: utiliser 'date' au lieu de 'date_creation'
                "date_creation": devis.date.isoformat() if devis.date else None,
                "cabinet_info": cabinet_info,
                "comptable_google_id": comptable_google_id,
            }
            
            devis_data.append(devis_item)
            print(f"   ✅ Devis {devis.numero}: {devis.statut} - Cabinet: {cabinet_info.get('nom', 'N/A') if isinstance(cabinet_info, dict) else 'N/A'}")
        
        print(f"✅ Retour de {len(devis_data)} devis en cours")
        print(f"{'='*60}\n")
        
        return Response({
            "success": True,
            "devis_count": len(devis_data),
            "devis": devis_data
        })
        
    except Exception as e:
        print(f"❌ Erreur get_devis_in_progress: {e}")
        import traceback
        traceback.print_exc()
        print(f"{'='*60}\n")
        return Response(
            {"error": str(e), "devis": []},
            status=500
        )