# truthlens/wsgi.py — WSGI (Web Server Gateway Interface) entry point.
# Used by synchronous production servers like gunicorn or uWSGI.
# When deploying: gunicorn truthlens.wsgi:application

import os
from django.core.wsgi import get_wsgi_application

# Default to production settings so a misconfigured deployment never silently
# runs with DEBUG=True. Developers must explicitly set the env var to local.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'truthlens.settings.production')

# Django builds the WSGI callable that the server uses to handle requests.
application = get_wsgi_application()
