"""
Django settings for cestino_masa_madre project.

Prototipo funcional (Unidad 2) para la panadería Cestino Masa Madre.
Base de datos: PostgreSQL (servidor de base de datos independiente de la
aplicación). La conexión y los secretos se leen de variables de entorno
(ver .env.example y README.md).
"""

import os
from pathlib import Path
import os
from pathlib import Path
import dj_database_url  
BASE_DIR = Path(__file__).resolve().parent.parent

# En producción SECRET_KEY, DEBUG y ALLOWED_HOSTS deben definirse por variables
# de entorno; los valores por defecto sirven solo para desarrollo local.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-cestino-prototipo-academico-cambiar-en-produccion",
)

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

ALLOWED_HOSTS = ["*"]

# Orígenes HTTPS de confianza (p. ej. un túnel para probar la app en el teléfono).
CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "productos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "cestino_masa_madre.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "productos" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "cestino_masa_madre.wsgi.application"

# Base de datos.
# - Por defecto: PostgreSQL (servidor aparte, con usuario y contraseña), que es
#   la base de datos del diseño del proyecto y la que se usó en las pruebas de carga.
# - Modo rápido: si se define DJANGO_DB=sqlite se usa SQLite (un solo archivo local,
#   db.sqlite3, sin instalar nada). Sirve para revisar el prototipo sin PostgreSQL;
#   es lo que usa el archivo iniciar.bat / iniciar.sh.
if os.environ.get("DATABASE_URL"):
    DATABASES = {
        "default": dj_database_url.config(
            conn_max_age=600,
            ssl_require=True,
        )
    }
elif os.environ.get("DJANGO_DB", "").lower() == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "cestino"),
            "USER": os.environ.get("DB_USER", "cestino"),
            "PASSWORD": os.environ.get("DB_PASSWORD", "cestino"),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "5432"),
            "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "0")),
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
# No hace falta declarar STATICFILES_DIRS: el finder de apps de Django
# (AppDirectoriesFinder) ya descubre automáticamente productos/static/.
STATIC_ROOT = BASE_DIR / "static_media"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Seguridad de sesión (ver informe, sección 14 "Medidas básicas de
# seguridad"): cookies HttpOnly por defecto en Django, expiración razonable.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_AGE = 1209600  # 2 semanas
CSRF_COOKIE_HTTPONLY = False  # debe ser legible por el navegador para enviarlo en formularios
# En producción con HTTPS, activar además:
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE = True

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "index"
LOGOUT_REDIRECT_URL = "index"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Traduce el tag "error" de messages al color de Bootstrap "danger".
from django.contrib.messages import constants as message_constants  # noqa: E402

MESSAGE_TAGS = {
    message_constants.ERROR: "danger",
}

# Endurecimiento para producción (se activa cuando DJANGO_DEBUG=0).
# Se asume HTTPS terminado en Nginx, que envía X-Forwarded-Proto.
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
