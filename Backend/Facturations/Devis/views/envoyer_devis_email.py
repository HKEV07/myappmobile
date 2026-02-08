from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from django.core.cache import cache

from core.models.models_tables import Devis
from Facturations.Devis.tasks import send_devis_email_task


@method_decorator(csrf_protect, name="dispatch")
class EnvoyerDevisEmailAPIView(APIView):
    """
    API pour envoyer un devis par email de manière asynchrone avec Celery
    """
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request, devis_id):
        data = request.data
        entreprise_id = data.get("entreprise_id")
        
        print(f"📧 Demande d'envoi email pour devis {devis_id}")
        print(f"🏢 Entreprise ID: {entreprise_id}")
        
        if not entreprise_id:
            return Response(
                {"success": False, "error": "Entreprise ID requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Vérifier que le devis existe
        devis = Devis.objects.filter(id=devis_id, entreprise_0_id=entreprise_id).first()
        
        if not devis:
            return Response(
                {"success": False, "error": "Devis non trouvé"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # ⭐ INITIALISER LE CACHE AVANT DE LANCER LA TÂCHE
        cache_key = f"devis_email_status_{devis_id}"
        cache.set(cache_key, {
            'status': 'PENDING',
            'message': 'Envoi de l\'email en attente de traitement...',
            'task_id': None
        }, 600)  # 10 minutes
        
        print(f"💾 Cache initialisé pour devis {devis_id}")
        
        # Lancer la tâche Celery asynchrone
        try:
            task = send_devis_email_task.delay(devis_id, entreprise_id)
            
            # ⭐ METTRE À JOUR LE CACHE AVEC LE TASK_ID
            cache.set(cache_key, {
                'status': 'STARTED',
                'message': 'Préparation de l\'email...',
                'task_id': task.id
            }, 600)
            
            print(f"🚀 Tâche Celery lancée - Task ID: {task.id}")
            
            return Response(
                {
                    "success": True,
                    "message": "Envoi de l'email en cours...",
                    "task_id": task.id,
                    "devis_id": devis_id,
                    "devis_numero": devis.numero
                },
                status=status.HTTP_202_ACCEPTED
            )
            
        except Exception as e:
            print(f"❌ Erreur lors du lancement de la tâche: {str(e)}")
            
            # ⭐ METTRE À JOUR LE CACHE EN CAS D'ERREUR
            cache.set(cache_key, {
                'status': 'FAILURE',
                'error': str(e),
                'task_id': None
            }, 600)
            
            return Response(
                {"success": False, "error": f"Erreur lors du lancement de l'envoi: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
