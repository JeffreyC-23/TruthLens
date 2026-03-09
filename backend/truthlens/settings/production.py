# settings/production.py — Production-only settings.
# Inherits everything from base.py, then applies stricter, deployment-safe overrides.
# Activate by setting: DJANGO_SETTINGS_MODULE=truthlens.settings.production

from .base import *  # Pull in all shared settings from base.py
import os

# Never run with DEBUG=True in production — it exposes stack traces to the public.
DEBUG = False

# DJANGO_SECRET_KEY must be set in the environment.
# Using os.environ[] (not .get()) means Django crashes at startup if it's missing —
# this is intentional, to prevent deployment with no secret key.
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']

# Comma-separated list of allowed hostnames. Crashes at startup if missing.
# Set on the server, e.g. ALLOWED_HOSTS=truthlens.com,www.truthlens.com
_allowed_hosts = os.environ.get('ALLOWED_HOSTS', '')
if not _allowed_hosts:
    raise ValueError('ALLOWED_HOSTS environment variable must be set in production.')
ALLOWED_HOSTS = _allowed_hosts.split(',')

# Comma-separated list of frontend origins allowed to make cross-origin requests.
# e.g. CORS_ALLOWED_ORIGINS=https://truthlens.com,https://www.truthlens.com
_cors_origins = os.environ.get('CORS_ALLOWED_ORIGINS', '')
if not _cors_origins:
    raise ValueError('CORS_ALLOWED_ORIGINS environment variable must be set in production.')
CORS_ALLOWED_ORIGINS = _cors_origins.split(',')

# Force HTTPS — redirect all HTTP requests and set secure cookie/HSTS headers.
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000        # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
