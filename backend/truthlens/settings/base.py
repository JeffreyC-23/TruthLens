# settings/base.py — Shared settings inherited by all environments (local, production).
# Never run Django directly with base.py. Always use local.py or production.py,
# which import from here and then override what they need.

from pathlib import Path
from urllib.parse import unquote, urlparse
import os

from dotenv import load_dotenv

# Load variables from the backend/.env file into os.environ.
# This lets us keep secrets (API keys, Django secret key) out of source code.
# The dev reloader keeps the environment from the first startup, so a later
# .env edit would otherwise stay invisible until the process is killed.
# Local runs let the file win. Production keeps variables set by the host.
_settings_module = os.environ.get('DJANGO_SETTINGS_MODULE', '')
_env_overrides = _settings_module.endswith('.local') or _settings_module.endswith('.desktop')
load_dotenv(override=_env_overrides)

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

# Allow custom guest token header on cross-origin SPA requests.
CORS_ALLOW_HEADERS = [
    'accept',
    'authorization',
    'content-type',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
    'x-guest-token',
]

# Installed apps — only what TruthLens actually needs (no auth/admin bloat).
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

def _database_config():
    """Use Supabase Postgres when DATABASE_URL is set; otherwise local SQLite."""
    url = (os.environ.get('DATABASE_URL') or '').strip()
    if not url:
        return {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR / 'db.sqlite3',
            }
        }
    parsed = urlparse(url)
    hostname = parsed.hostname or ''
    # Transaction pooler (port 6543) should not reuse connections inside Django.
    is_transaction_pooler = parsed.port == 6543 or ':6543' in url
    return {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': unquote(parsed.path.lstrip('/') or 'postgres'),
            'USER': unquote(parsed.username or ''),
            'PASSWORD': unquote(parsed.password or ''),
            'HOST': hostname,
            'PORT': parsed.port or 5432,
            'CONN_MAX_AGE': 0 if is_transaction_pooler else 60,
            'OPTIONS': {'sslmode': 'require'},
        }
    }


DATABASES = _database_config()

# Supabase Auth — used to verify Bearer JWTs on history endpoints.
# The frontend talks to Supabase only for login; Django is the app API.
SUPABASE_URL = os.environ.get('SUPABASE_URL', '').rstrip('/')
SUPABASE_JWT_SECRET = os.environ.get('SUPABASE_JWT_SECRET', '')

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True    # Enables Django's translation framework
USE_TZ = True      # Store datetimes as UTC in the database

STATIC_URL = '/static/'

# Packaged desktop release overrides these in settings/desktop.py.
DESKTOP_MODE = False
SERVE_FRONTEND = False
DESKTOP_USER_ID = ''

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
GEMINI_MODEL = os.environ.get('GEMINI_MODEL', 'gemini-3.8-flash')

# --- Anthropic (Claude) ---
# Anthropic API key. claude-haiku-4-5 is fast and cost-efficient.
ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY', '')
ANTHROPIC_MODEL = os.environ.get('ANTHROPIC_MODEL', 'claude-haiku-4-5-20251001')

# --- Evidence agent (keyless fact-check lookup) ---
# Optional project key for Google's Fact Check Tools API. Users never supply this.
# When it is empty, the Evidence agent still cites Wikipedia and leaves claims unverified.
FACT_CHECK_API_KEY = os.environ.get('FACT_CHECK_API_KEY', '')

# --- Guest tokens + daily quotas ---
GUEST_TOKEN_SECRET = os.environ.get('GUEST_TOKEN_SECRET', '') or SECRET_KEY
GUEST_DAILY_ANALYZE_LIMIT = int(os.environ.get('GUEST_DAILY_ANALYZE_LIMIT', '2'))
USER_DAILY_ANALYZE_LIMIT = int(os.environ.get('USER_DAILY_ANALYZE_LIMIT', '50'))
IP_DAILY_ANALYZE_LIMIT = int(os.environ.get('IP_DAILY_ANALYZE_LIMIT', '20'))
# Successful analyses in this window pause the account until an admin resumes it.
BURST_ANALYZE_LIMIT = int(os.environ.get('BURST_ANALYZE_LIMIT', '8'))
BURST_WINDOW_SECONDS = int(os.environ.get('BURST_WINDOW_SECONDS', '600'))

# Comma-separated admin allowlists (in addition to Supabase app_metadata.role=admin).
ADMIN_EMAILS = [
    e.strip().lower()
    for e in os.environ.get('ADMIN_EMAILS', '').split(',')
    if e.strip()
]
ADMIN_USER_IDS = [
    u.strip()
    for u in os.environ.get('ADMIN_USER_IDS', '').split(',')
    if u.strip()
]

# --- Django REST Framework ---
# Lock DRF to JSON only — we don't need the browsable HTML API renderer.
# Analyze endpoints stay public. History endpoints require a verified Supabase JWT.
# UNAUTHENTICATED_USER=None avoids loading django.contrib.auth.
REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'analysis.authentication.SupabaseJWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'UNAUTHENTICATED_USER': None,

    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': os.environ.get('THROTTLE_ANON_RATE', '10/minute'),
        'analysis_anon': os.environ.get('THROTTLE_AI_RATE', '3/minute'),
        'analysis_user': os.environ.get('THROTTLE_USER_AI_RATE', '10/minute'),
        'user': os.environ.get('THROTTLE_USER_RATE', '30/minute'),
    },

    'EXCEPTION_HANDLER': 'truthlens.exceptions.throttle_exception_handler',
}
