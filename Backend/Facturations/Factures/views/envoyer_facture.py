# Facturations/Factures/views/envoyer_facture.py

from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from django.core.cache import cache

from core.models.models_tables import FacturationFacture
from Facturations.Factures.tasks import send_facture_email_task


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def envoyer_facture_email(request, facture_id):
    """
    API pour envoyer une facture par email de manière asynchrone avec Celery
    
    Cette fonction lance une tâche Celery qui va :
    1. Générer le PDF de la facture
    2. Récupérer l'email du client
    3. Envoyer l'email avec le PDF en pièce jointe
    4. Mettre à jour le statut de la facture à "Envoyée"
    
    Paramètres:
    - facture_id: ID de la facture à envoyer
    - entreprise_id: ID de l'entreprise (dans le body JSON)
    
    Retourne:
    - 202 ACCEPTED: Tâche lancée avec succès
    - 400 BAD REQUEST: Paramètres manquants
    - 404 NOT FOUND: Facture introuvable
    - 500 SERVER ERROR: Erreur lors du lancement de la tâche
    
    Exemple d'utilisation:
    POST /api/Facturations/Factures/123/envoyer_email/
    Body: {"entreprise_id": 1}
    
    Réponse:
    {
        "success": true,
        "message": "Envoi de l'email en cours...",
        "task_id": "abc123-def456",
        "facture_id": 123,
        "facture_numero": "F-2024-001"
    }
    """
    data = request.data or {}
    entreprise_id = data.get('entreprise_id') or request.headers.get('Entreprise-ID')
    
    print(f"📧 Demande d'envoi email pour facture {facture_id}")
    print(f"🏢 Entreprise ID: {entreprise_id}")
    
    # Validation de l'entreprise_id
    if not entreprise_id:
        return Response(
            {"success": False, "error": "Entreprise ID requis"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Vérifier que la facture existe
    try:
        facture = FacturationFacture.objects.get(id=facture_id, entreprise_0_id=entreprise_id)
    except FacturationFacture.DoesNotExist:
        return Response(
            {"success": False, "error": "Facture non trouvée"},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # ⭐ INITIALISER LE CACHE AVANT DE LANCER LA TÂCHE
    cache_key = f"facture_email_status_{facture_id}"
    cache.set(cache_key, {
        'status': 'PENDING',
        'message': 'Envoi de l\'email en attente de traitement...',
        'task_id': None
    }, 600)  # 10 minutes
    
    print(f"💾 Cache initialisé pour facture {facture_id}")
    
    # Lancer la tâche Celery asynchrone
    try:
        task = send_facture_email_task.delay(facture_id, entreprise_id)
        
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
                "facture_id": facture_id,
                "facture_numero": facture.numero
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
