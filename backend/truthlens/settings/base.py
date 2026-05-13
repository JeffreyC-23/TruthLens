# settings/base.py — Shared settings inherited by all environments (local, production).
# Never run Django directly with base.py. Always use local.py or production.py,
# which import from here and then override what they need.

from pathlib import Path
import os

from dotenv import load_dotenv

# Load variables from the backend/.env file into os.environ.
# This lets us keep secrets (API keys, Django secret key) out of source code.
load_dotenv()

# BASE_DIR resolves to the backend/ folder.
# Path(__file__) = backend/truthlens/settings/base.py
# .parent        = backend/truthlens/settings/
# .parent.parent = backend/truthlens/
# .parent.parent.parent = backend/   ← this is BASE_DIR
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Django's cryptographic signing key. Used for sessions, tokens, etc.
# In production this MUST be a long random string stored only in the env.
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    raise ValueError('DJANGO_SECRET_KEY environment variable is not set.')

# DEBUG is off by default here. local.py turns it on for development.
# Never deploy with DEBUG=True — it exposes stack traces to users.
DEBUG = False

# Which hostnames Django is allowed to serve. Overridden per environment.
ALLOWED_HOSTS = []

# Intentionally minimal INSTALLED_APPS — TruthLens is a stateless public API with no login
# system. django.contrib.auth, admin, and sessions are deliberately absent.
# Do NOT add them back without also enabling authentication on the DRF endpoints.
INSTALLED_APPS = [
    'django.contrib.contenttypes',  # Required by DRF internally
    'django.contrib.staticfiles',   # Serves static files
    'rest_framework',               # Django REST Framework — our API layer
    'corsheaders',                  # Handles CORS so the React frontend can call us
    'analysis',                     # Our custom app containing all analysis logic
]

# Middleware runs on every request/response in order.
MIDDLEWARE = [
    # CorsMiddleware MUST be first so it can add CORS headers before any other response.
    'corsheaders.middleware.CorsMiddleware',
    # CommonMiddleware handles basic HTTP housekeeping (trailing slashes, ETags, etc.).
    'django.middleware.common.CommonMiddleware',
]

# Tells Django where to find the root URL configuration file.
ROOT_URLCONF = 'truthlens.urls'

# Points Django at the WSGI app for synchronous deployment (e.g., gunicorn).
WSGI_APPLICATION = 'truthlens.wsgi.application'

# Database — SQLite for now (zero setup, file-based).
# For production, swap ENGINE to django.db.backends.postgresql and add credentials.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',  # stored at backend/db.sqlite3
    }
}

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'truthlens-analysis',
    }
}

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{asctime} {levelname} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'WARNING',
    },
    'loggers': {
        'analysis': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'truthlens': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True    # Enables Django's translation framework
USE_TZ = True      # Store datetimes as UTC in the database

STATIC_URL = '/static/'

# Default primary key type for auto-generated model IDs.
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --- OpenAI ---
# The API key is read from .env so it's never committed to git.
# OPENAI_MODEL defaults to gpt-4o but can be overridden per environment.
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')
OPENAI_MODEL = os.environ.get('OPENAI_MODEL', 'gpt-4o')

# --- Gemini ---
# Google Generative AI key. gemini-1.5-flash is fast and free-tier friendly.
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')
GEMINI_MODEL = os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash')

# --- Anthropic (Claude) ---
# Anthropic API key. claude-haiku-4-5 is fast and cost-efficient.
ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY', '')
ANTHROPIC_MODEL = os.environ.get('ANTHROPIC_MODEL', 'claude-haiku-4-5-20251001')

# --- Django REST Framework ---
# Lock DRF to JSON only — we don't need the browsable HTML API renderer.
# Disable authentication entirely — TruthLens has no login system.
# Without this, DRF tries to import django.contrib.auth which isn't in INSTALLED_APPS.
REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',  # All responses are JSON
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',      # Only accept JSON request bodies
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [],         # No auth — public API
    'DEFAULT_PERMISSION_CLASSES': [],             # No permissions — open to all
    'UNAUTHENTICATED_USER': None,                 # Don't load django.contrib.auth at all

    # --- Rate Limiting ---
    # AnonRateThrottle limits by IP address (no login system, so all users are "anon").
    # Requests that exceed the limit receive a 429 Too Many Requests response automatically.
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
    ],
    # Two-tier throttle strategy — both rates are configurable via environment variables:
    #   anon          → THROTTLE_ANON_RATE  (global fallback, default 10/minute)
    #   analysis_anon → THROTTLE_AI_RATE    (AI endpoints only, default 3/minute)
    'DEFAULT_THROTTLE_RATES': {
        'anon': os.environ.get('THROTTLE_ANON_RATE', '10/minute'),
        'analysis_anon': os.environ.get('THROTTLE_AI_RATE', '3/minute'),
    },

    # Custom exception handler returns a structured JSON body on 429 instead of
    # DRF's default {"detail": "..."} format.
    'EXCEPTION_HANDLER': 'truthlens.exceptions.throttle_exception_handler',
}
