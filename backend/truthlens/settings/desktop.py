# settings/desktop.py — Packaged local app (GitHub Release zip).
# Activate with: DJANGO_SETTINGS_MODULE=truthlens.settings.desktop
# Serves the built React UI and /api from one process on 127.0.0.1.

from .base import *  # noqa: F403
import os
import uuid
from pathlib import Path

DEBUG = False

ALLOWED_HOSTS = ['127.0.0.1', 'localhost']

CORS_ALLOWED_ORIGINS = [
    'http://127.0.0.1:8765',
    'http://localhost:8765',
]

# Packaged frontend next to backend/ in the release zip.
FRONTEND_DIST_DIR = Path(
    os.environ.get(
        'TRUTHLENS_FRONTEND_DIST',
        str(BASE_DIR.parent / 'frontend-dist'),  # noqa: F405
    )
)
SERVE_FRONTEND = True
DESKTOP_MODE = True

# Always local SQLite — never the team hosted Postgres.
DATABASES = {  # noqa: F405
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',  # noqa: F405
    }
}

# Local HTTP only.
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Users pay their own API providers — relax caps that protected the team bill.
GUEST_DAILY_ANALYZE_LIMIT = int(os.environ.get('GUEST_DAILY_ANALYZE_LIMIT', '1000'))
USER_DAILY_ANALYZE_LIMIT = int(os.environ.get('USER_DAILY_ANALYZE_LIMIT', '1000'))
IP_DAILY_ANALYZE_LIMIT = int(os.environ.get('IP_DAILY_ANALYZE_LIMIT', '1000'))
REST_FRAMEWORK = {  # noqa: F405
    **REST_FRAMEWORK,  # noqa: F405
    'DEFAULT_THROTTLE_RATES': {
        'anon': os.environ.get('THROTTLE_ANON_RATE', '120/minute'),
        'analysis_anon': os.environ.get('THROTTLE_AI_RATE', '60/minute'),
        'analysis_user': os.environ.get('THROTTLE_USER_AI_RATE', '60/minute'),
        'user': os.environ.get('THROTTLE_USER_RATE', '120/minute'),
    },
}

# Stable local identity for conversation history (no Supabase).
_desktop_uid = (os.environ.get('DESKTOP_USER_ID') or '').strip()
if not _desktop_uid:
    _desktop_uid = str(uuid.uuid4())
    os.environ['DESKTOP_USER_ID'] = _desktop_uid
DESKTOP_USER_ID = _desktop_uid

# Persist identity into .env so history survives restarts (launcher also writes this).
try:
    from analysis.services.local_keys import _write_env_file, env_path

    _write_env_file(env_path(), {'DESKTOP_USER_ID': DESKTOP_USER_ID})
except Exception:
    pass
