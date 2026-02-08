"""
Minimal Django settings used for local test runs.

This file is intended only for local CI reproduction and test runs.
It avoids calling external services (Key Vault) and uses an in-memory
SQLite database.
"""
SECRET_KEY = "test-secret"
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

MIDDLEWARE = []

ROOT_URLCONF = None

# Minimal password validators (none)
AUTH_PASSWORD_VALIDATORS = []

USE_TZ = True
