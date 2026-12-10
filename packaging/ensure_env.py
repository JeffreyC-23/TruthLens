#!/usr/bin/env python3
"""Create backend/.env with DJANGO_SECRET_KEY + DESKTOP_USER_ID if missing."""

from __future__ import annotations

import secrets
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV_PATH = ROOT / 'backend' / '.env'
EXAMPLE = ROOT / '.env.example'


def main() -> None:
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
    elif EXAMPLE.is_file():
        lines = EXAMPLE.read_text(encoding='utf-8').splitlines()

    updates = {}
    if not existing.get('DJANGO_SECRET_KEY') or existing.get('DJANGO_SECRET_KEY', '').startswith('your-'):
        updates['DJANGO_SECRET_KEY'] = secrets.token_urlsafe(48)
    if not existing.get('DESKTOP_USER_ID'):
        updates['DESKTOP_USER_ID'] = str(uuid.uuid4())
    # Leave AI keys empty for Settings UI.
    for key in ('OPENAI_API_KEY', 'GEMINI_API_KEY', 'ANTHROPIC_API_KEY'):
        if key not in existing:
            updates.setdefault(key, '')

    if not lines and not ENV_PATH.is_file():
        lines = [f'{k}={v}' for k, v in {
            'DJANGO_SECRET_KEY': updates.get('DJANGO_SECRET_KEY', secrets.token_urlsafe(48)),
            'DESKTOP_USER_ID': updates.get('DESKTOP_USER_ID', str(uuid.uuid4())),
            'OPENAI_API_KEY': '',
            'GEMINI_API_KEY': '',
            'ANTHROPIC_API_KEY': '',
        }.items()]
        ENV_PATH.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        print(f'Wrote {ENV_PATH}')
        return

    if not updates:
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
    ENV_PATH.write_text('\n'.join(out).rstrip() + '\n', encoding='utf-8')
    print(f'Updated {ENV_PATH}')


if __name__ == '__main__':
    main()
