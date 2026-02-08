from celery_config import app as celery_app
from Revision.Journaux.services.comptes_defaut_service import reinitialize_ecritures_for_journal as service_reinitialize


@celery_app.task(bind=True, max_retries=3, name='revision.journaux.reinitialize_ecritures')
def reinitialize_ecritures_task(self, journal_id, entreprise_id):
    """
    Tâche Celery asynchrone pour réinitialiser les écritures avec les comptes par défaut
    
    Args:
        journal_id: ID du journal comptable
        entreprise_id: ID de l'entreprise
    
    Returns:
        dict: Résultat avec message et nombre de lignes mises à jour
    """
    try:
        print(f"🚀 Tâche Celery: Réinitialisation des écritures pour journal_id={journal_id}, entreprise_id={entreprise_id}")
        
        result, status = service_reinitialize(journal_id, entreprise_id)
        
        print(f"✅ Tâche Celery complétée: {result}")
        
        return {
            'status': 'success',
            'result': result,
            'http_status': status
        }
    except Exception as exc:
        print(f"❌ Erreur dans la tâche Celery: {str(exc)}")
        # Retry avec délai exponentiel
        raise self.retry(exc=exc, countdown=5)
