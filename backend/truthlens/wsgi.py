# truthlens/wsgi.py — WSGI (Web Server Gateway Interface) entry point.
# Used by synchronous production servers like gunicorn or uWSGI.
# When deploying: gunicorn truthlens.wsgi:application

import os
from django.core.wsgi import get_wsgi_application

# Default to local settings; production deployments override this env var.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'truthlens.settings.local')

# Django builds the WSGI callable that the server uses to handle requests.
application = get_wsgi_application()
