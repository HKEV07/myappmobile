"""Application Configuration pour Entreprises"""
from django.apps import AppConfig


class EntreprisesConfig(AppConfig):
    """Configuration de l'application Entreprises"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'Entreprises'
    
    def ready(self):
        """
        Charger les signaux Django au démarrage de l'application
        """
        import Entreprises.signals  # noqa: F401
