#!/usr/bin/env python
# manage.py — Django's command-line utility for administrative tasks.
# This is the entry point for all Django CLI commands, e.g.:
#   python manage.py runserver   → starts the dev server
#   python manage.py migrate     → applies database migrations
#   python manage.py shell       → opens a Django REPL
# You run this file directly from the backend/ directory.

import os
import sys


def main():
    # Set the default settings module to local (dev) if not already set.
    # To use a different environment (e.g., production), override this env var
    # before running: DJANGO_SETTINGS_MODULE=truthlens.settings.production
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'truthlens.settings.local')

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        # If Django can't be imported, the virtual environment is probably not activated.
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH? Did you forget to activate a virtual environment?"
        ) from exc

    # Hand off control to Django, passing the CLI arguments (e.g., "runserver", "migrate").
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
