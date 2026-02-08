# celery_config.py
import os
from celery import Celery
from django.conf import settings

# Définir le module de settings Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Créer l'instance Celery
app = Celery('claris')

# Charger la configuration depuis Django settings avec le namespace 'CELERY'
app.config_from_object('django.conf:settings', namespace='CELERY')

# Configuration explicite du broker (IMPORTANT)
app.conf.broker_url = settings.BROKER_URL
app.conf.result_backend = settings.CELERY_RESULT_BACKEND

# 🔍 DEBUG - Afficher la configuration au démarrage
print("=" * 80)
print("🔍 Configuration Celery chargée:")
print(f"   BROKER_URL: {app.conf.broker_url}")
print(f"   RESULT_BACKEND: {app.conf.result_backend}")

# ✅ DÉSACTIVER LE MODE EAGER POUR LE DÉVELOPPEMENT
# Commentez ou supprimez ces lignes :
# app.conf.task_always_eager = True
# app.conf.task_eager_propagates = True

# ✅ NOUVEAU : Configuration pour le mode asynchrone
app.conf.task_always_eager = False  # ✅ Forcer le mode asynchrone
app.conf.task_eager_propagates = False

print("🚀 MODE ASYNCHRONE: Les tâches Celery s'exécutent via le worker")
print("=" * 80)

# Découvrir automatiquement les tâches dans les apps Django
app.autodiscover_tasks()

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')