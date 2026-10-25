# settings/local.py — Development-only settings.
# Inherits everything from base.py, then overrides what's different in dev.
# This is the file manage.py points to by default.

from .base import *  # Pull in all shared settings from base.py

# Enable debug mode in development.
# Shows detailed error pages and stack traces in the browser.
DEBUG = True

# Allow requests from localhost when running the dev server.
ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# Allow the Vite dev server (React frontend) to make cross-origin requests to Django.
# Port 5173 is Vite's default dev port.
# Without this, the browser blocks all API calls from the frontend (CORS error).
CORS_ALLOWED_ORIGINS = [
    'http://localhost:5173',
    'http://127.0.0.1:5173',
    'http://localhost:5174',
    'http://127.0.0.1:5174',
]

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
