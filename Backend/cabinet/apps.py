"""
Configuration de l'application Django Cabinet
"""
from django.apps import AppConfig


class CabinetConfig(AppConfig):
    """Configuration du module Cabinet"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'cabinet'
    verbose_name = 'Gestion Cabinet Comptable'
    
    def ready(self):
        """
        Code à exécuter lorsque l'application est prête
        Peut être utilisé pour enregistrer des signaux, etc.
        """
        # Importer les signaux si nécessaire
        # import cabinet.signals
        pass