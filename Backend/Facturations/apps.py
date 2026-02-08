from django.apps import AppConfig, apps


class FacturesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'Facturations'
    def ready(self):
        """
        Properly perform celery imports here.
        """

        for app_config in apps.get_app_configs():
            try:
                __import__(app_config.module.__name__ + '.tasks')
                __import__(app_config.module.__name__ + '.tasks.beat')
            except ImportError:  # means the module didn't exist, we're fine
                pass
        
        # Enregistrer les signaux pour la gestion des mandats
        try:
            from Facturations.Devis.signals import create_mandate_on_devis_validation
            print("✅ Signal devis → mandat enregistré")
        except ImportError:
            print("⚠️ Signal devis → mandat non disponible")
            
