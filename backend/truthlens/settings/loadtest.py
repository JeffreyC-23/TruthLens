# settings/loadtest.py — Settings for load/stress testing ONLY.
# Never use in production.
#
# Differences from local.py:
#   * Uses its own throwaway SQLite file (loadtest.sqlite3), so usage events
#     from the test never touch backend/db.sqlite3 or a Supabase database.
#   * Does NOT let backend/.env override the environment (the module name does
#     not end in ".local"), so the placeholder API keys and relaxed limits
#     passed on the command line win. Combined with TRUTHLENS_MOCK_MODE=1,
#     no real AI provider is ever called.

from .base import *  # noqa: F401,F403

DEBUG = False
ALLOWED_HOSTS = ['localhost', '127.0.0.1']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'loadtest.sqlite3',  # noqa: F405
        'OPTIONS': {'timeout': 20},
    }
}
