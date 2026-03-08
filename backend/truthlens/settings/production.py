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

# Comma-separated list of allowed hostnames.
# Set the ALLOWED_HOSTS env var on the server, e.g. "truthlens.com,www.truthlens.com"
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '').split(',')

# Comma-separated list of frontend origins allowed to make cross-origin requests.
# e.g. "https://truthlens.com,https://www.truthlens.com"
CORS_ALLOWED_ORIGINS = os.environ.get('CORS_ALLOWED_ORIGINS', '').split(',')
