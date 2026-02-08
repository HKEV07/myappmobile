"""
Django settings for config project.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
import dj_database_url
from corsheaders.defaults import default_headers
from Connection.keyvault.secure_connection import get_connection_string_from_keyvault
from decouple import config

load_dotenv()

# === BASE DIRECTORY ===
BASE_DIR = Path(__file__).resolve().parent.parent

# === CLÉ SECRÈTE ===
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "fallback-key-if-not-found")

# === MODE DEBUG ===
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
print("frontend URL:", FRONTEND_URL)

# === HÔTES AUTORISÉS ===
ALLOWED_HOSTS = os.getenv(
    "ALLOWED_HOSTS", 
    "localhost,127.0.0.1,10.0.2.2,gantleted-unbreathed-jamir.ngrok-free.dev,lcaidevclariswa02.azurewebsites.net,carin-unpanoplied-marquitta.ngrok-free.dev"
).split(",")

# === APPLICATIONS DJANGO ===
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework.authtoken',
    'Auth',
    'corsheaders',
    'Utilisateurs',
    'Achats',
    'PlanComptable',
    'Banque',
    'Relives_bancaires',
    'Dashboard',
    'Entreprises.apps.EntreprisesConfig',
    'Categorisation',
    'Immobilisations',
    'Ventes',
    'Tva_operations',
    'Revision',
    'Saisie_Comptable',
    'Facturations',
    'core',
    'Comptable',
    'Groupe',
    'Stocker_document',
    'cabinet',
    'whatsapp',
    
]

# === REST FRAMEWORK CONFIGURATION ===
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
}

# === AZURE COMMUNICATION SERVICES ===
ACS_CONNECTION_STRING = config('ACS_CONNECTION_STRING')
ACS_CHANNEL_ID = config('ACS_CHANNEL_ID')
ACS_PHONE_NUMBER = config('ACS_PHONE_NUMBER')
print(f"ACS_CHANNEL_ID: {ACS_CHANNEL_ID}")
print(f"ACS_PHONE_NUMBER: {ACS_PHONE_NUMBER}")

# === CONFIGURATION CORS ===
CORS_ALLOW_CREDENTIALS = True

# Parse CORS_ALLOWED_ORIGINS from env or use FRONTEND_URL
_cors_origins = os.getenv("CORS_ALLOWED_ORIGINS")
if _cors_origins:
    CORS_ALLOWED_ORIGINS = _cors_origins.split(",")
else:
    CORS_ALLOWED_ORIGINS = [FRONTEND_URL] if FRONTEND_URL else []

print(f"CORS_ALLOWED_ORIGINS: {CORS_ALLOWED_ORIGINS}")
print(f"CORS_ALLOW_CREDENTIALS: {CORS_ALLOW_CREDENTIALS}")

# Allow frontend to send common headers including X-CSRFToken
CORS_ALLOW_HEADERS = list(default_headers) + [
    'X-CSRFToken',
    'X-Requested-With',
    'X-CSRF-Token',
    'csrf-token',
]

# === CONFIGURATION CSRF/COOKIES POUR AZURE ===
# ⚠️ IMPORTANT: Azure nécessite SameSite=None + Secure=True pour les cookies cross-origin
# CSRF_COOKIE_SECURE = True  # ✅ Toujours True sur Azure (HTTPS obligatoire)
# CSRF_COOKIE_SAMESITE = "None"  # ✅ Obligatoire pour cross-origin
CSRF_COOKIE_SECURE = False if DEBUG else True
CSRF_COOKIE_SAMESITE = "Lax" if DEBUG else "None"
CSRF_COOKIE_HTTPONLY = False  # ✅ Permet au JS d'accéder au token CSRF
CSRF_COOKIE_DOMAIN = None  # Laissez Django gérer automatiquement
CSRF_USE_SESSIONS = False
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS if CORS_ALLOWED_ORIGINS else []

# SESSION_COOKIE_SECURE = True  # ✅ Toujours True sur Azure
# SESSION_COOKIE_SAMESITE = "None"  # ✅ Obligatoire pour cross-origin
SESSION_COOKIE_SECURE = False if DEBUG else True
SESSION_COOKIE_SAMESITE = "Lax" if DEBUG else "None"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_NAME = "sessionid"
SESSION_COOKIE_AGE = 900  # 🔥 15 minutes en secondes
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_COOKIE_DOMAIN = None  # Laissez Django gérer

SESSION_SAVE_EVERY_REQUEST = True

# === LOGS DE CONFIGURATION (pour debug) ===
print("\n" + "="*60)
print("🔒 SECURITY CONFIGURATION")
print("="*60)
print(f"DEBUG: {DEBUG}")
print(f"FRONTEND_URL: {FRONTEND_URL}")
print(f"CORS_ALLOW_CREDENTIALS: {CORS_ALLOW_CREDENTIALS}")
print(f"CORS_ALLOWED_ORIGINS: {CORS_ALLOWED_ORIGINS}")
print(f"CSRF_TRUSTED_ORIGINS: {CSRF_TRUSTED_ORIGINS}")
print(f"SESSION_COOKIE_SECURE: {SESSION_COOKIE_SECURE}")
print(f"SESSION_COOKIE_SAMESITE: {SESSION_COOKIE_SAMESITE}")
print(f"SESSION_SAVE_EVERY_REQUEST: {SESSION_SAVE_EVERY_REQUEST}")
print(f"CSRF_COOKIE_SECURE: {CSRF_COOKIE_SECURE}")
print(f"CSRF_COOKIE_SAMESITE: {CSRF_COOKIE_SAMESITE}")
print("="*60 + "\n")

# === JWT CONFIGURATION ===
from datetime import timedelta
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# === MIDDLEWARE ===
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'config.middleware.CustomCsrfValidationMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'config.auto_logout.AutoLogoutMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'config.middleware.CSRFDebugMiddleware',
]

ROOT_URLCONF = 'config.urls'

# === TEMPLATES ===
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / "templates"],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# === BASE DE DONNÉES (Azure Key Vault + PostgreSQL) ===
try:
    connection_url = get_connection_string_from_keyvault()
    DATABASES = {
        'default': dj_database_url.parse(connection_url, conn_max_age=600)
    }
    print("✅ Database: Azure PostgreSQL (via Key Vault)")
except Exception as e:
    print(f"⚠️ Erreur de connexion à Azure Key Vault : {e}")
    print("📍 Utilisation de SQLite en local comme fallback...")
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# === VALIDATEURS DE MOTS DE PASSE ===
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# === LOCALISATION ===
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Europe/Paris'
USE_I18N = True
USE_TZ = True

# === FICHIERS STATIQUES ===
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / "static"]

# === FICHIERS MÉDIA ===
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# === CELERY CONFIGURATION ===
REDIS_HOST = os.getenv('REDIS_HOST', 'claris.redis.cache.windows.net')
REDIS_PORT = os.getenv('REDIS_PORT', '6380')
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')
_raw_redis_db = os.getenv('CELERY_REDIS_DB', '0')

try:
    _redis_db_int = int(_raw_redis_db)
except (TypeError, ValueError):
    print(f"⚠️ CELERY_REDIS_DB invalide ('{_raw_redis_db}'), utilisation de 0 par défaut")
    _redis_db_int = 0

if _redis_db_int != 0:
    print(f"⚠️ Azure Redis n'autorise que la base 0. Forçage à 0.")
    _redis_db_int = 0

CELERY_REDIS_DB = str(_redis_db_int)
BROKER_URL = f'rediss://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{CELERY_REDIS_DB}?ssl_cert_reqs=none'
CELERY_BROKER_URL = BROKER_URL
CELERY_RESULT_BACKEND = BROKER_URL
CELERY_ACCEPT_CONTENT = ['application/json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'
CELERY_TASK_RESULT_EXPIRES = 3600
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

# === AZURE SPEECH CONFIGURATION ===
AZURE_SPEECH_KEY = os.environ.get('AZURE_SPEECH_KEY', '')
AZURE_SPEECH_REGION = os.environ.get('AZURE_SPEECH_REGION', 'eastus')
WHATSAPP_AUDIO_TRANSCRIPTION = 'azure'
AZURE_SPEECH_LANGUAGE = 'fr-FR'
AZURE_SPEECH_LANGUAGES = ['fr-FR', 'ar-MA', 'en-US']

print(f"🎤 Transcription audio: {WHATSAPP_AUDIO_TRANSCRIPTION}")
print(f"🗣️ Langue par défaut: {AZURE_SPEECH_LANGUAGE}")

# === CONFIGURATION LOGGING ===
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {asctime} {name} - {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
            'level': 'DEBUG',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs', 'claris.log'),
            'formatter': 'verbose',
            'level': 'DEBUG',
        },
        'email_file': {
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs', 'email.log'),
            'formatter': 'verbose',
            'level': 'DEBUG',
        },
        'registration_file': {
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs', 'registration.log'),
            'formatter': 'verbose',
            'level': 'DEBUG',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
        },
        'email_sender': {
            'handlers': ['console', 'email_file'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'utilisateurs.views': {
            'handlers': ['console', 'registration_file'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

# Créer le répertoire logs s'il n'existe pas
LOG_DIR = os.path.join(BASE_DIR, 'logs')
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# Auto logout timeout in seconds (default 1800 = 30 minutes)
AUTO_LOGOUT_TIMEOUT = int(os.getenv("AUTO_LOGOUT_TIMEOUT", "1800"))
