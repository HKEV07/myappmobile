from django.apps import AppConfig, apps


class WhatsappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'whatsapp'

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
            
