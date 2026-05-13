# truthlens/asgi.py — ASGI (Asynchronous Server Gateway Interface) entry point.
# Used by async-capable servers like uvicorn or Daphne.
# Enables WebSocket support and async request handling if needed in the future.
# Run with: uvicorn truthlens.asgi:application --reload

import os
from django.core.asgi import get_asgi_application

# Default to production settings so a misconfigured deployment never silently
# runs with DEBUG=True. Developers must explicitly set the env var to local.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'truthlens.settings.production')

# Django builds the ASGI callable that the server uses to handle requests.
application = get_asgi_application()
