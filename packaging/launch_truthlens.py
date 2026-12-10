#!/usr/bin/env python3
"""Start the packaged TruthLens app and open the browser."""

from __future__ import annotations

import os
import secrets
import sys
import threading
import time
import uuid
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / 'backend'
ENV_PATH = BACKEND / '.env'
PORT = int(os.environ.get('TRUTHLENS_PORT', '8765'))
HOST = '127.0.0.1'
URL = f'http://{HOST}:{PORT}'


def ensure_env() -> None:
    ENV_PATH.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[str, str] = {}
    lines: list[str] = []
    if ENV_PATH.is_file():
        lines = ENV_PATH.read_text(encoding='utf-8').splitlines()
        for raw in lines:
            stripped = raw.strip()
            if stripped and not stripped.startswith('#') and '=' in stripped:
                key, _, value = stripped.partition('=')
                existing[key.strip()] = value.strip().strip('"').strip("'")

    updates: dict[str, str] = {}
    if not existing.get('DJANGO_SECRET_KEY'):
        updates['DJANGO_SECRET_KEY'] = secrets.token_urlsafe(48)
    if not existing.get('DESKTOP_USER_ID'):
        updates['DESKTOP_USER_ID'] = str(uuid.uuid4())

    if not updates and ENV_PATH.is_file():
        return

    seen: set[str] = set()
    out: list[str] = []
    for raw in lines:
        stripped = raw.strip()
        if stripped and not stripped.startswith('#') and '=' in stripped:
            key = stripped.split('=', 1)[0].strip()
            if key in updates:
                out.append(f'{key}={updates[key]}')
                seen.add(key)
                continue
        out.append(raw)
    for key, value in updates.items():
        if key not in seen:
            out.append(f'{key}={value}')
    if not out:
        example = ROOT / '.env.example'
        if example.is_file():
            out = example.read_text(encoding='utf-8').splitlines()
            rewritten = []
            for raw in out:
                if raw.startswith('DJANGO_SECRET_KEY='):
                    rewritten.append(f'DJANGO_SECRET_KEY={updates.get("DJANGO_SECRET_KEY", secrets.token_urlsafe(48))}')
                else:
                    rewritten.append(raw)
            out = rewritten
            if 'DESKTOP_USER_ID' in updates:
                out.append(f'DESKTOP_USER_ID={updates["DESKTOP_USER_ID"]}')
        else:
            out = [f'{k}={v}' for k, v in updates.items()]
    ENV_PATH.write_text('\n'.join(out).rstrip() + '\n', encoding='utf-8')


def open_browser_later() -> None:
    time.sleep(1.5)
    try:
        webbrowser.open(URL)
    except Exception:
        pass


def main() -> int:
    if not BACKEND.is_dir():
        print('TruthLens backend folder is missing. Re-download the zip.')
        return 1

    ensure_env()
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'truthlens.settings.desktop')
    os.environ.setdefault('TRUTHLENS_FRONTEND_DIST', str(ROOT / 'frontend-dist'))

    import django
    from django.core.management import call_command

    django.setup()
    call_command('migrate', interactive=False, run_syncdb=True)

    threading.Thread(target=open_browser_later, daemon=True).start()
    print(f'TruthLens is starting at {URL}')
    print('Keep this window open while you use the app. Press Ctrl+C to stop.')
    call_command('runserver', f'{HOST}:{PORT}', use_reloader=False)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('\nTruthLens stopped.')
        raise SystemExit(0)
