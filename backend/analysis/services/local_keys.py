"""Read/write AI API keys in the local backend/.env file (desktop / BYOK)."""

from __future__ import annotations

import os
import re
from pathlib import Path

from django.conf import settings

KEY_NAMES = (
    'OPENAI_API_KEY',
    'GEMINI_API_KEY',
    'ANTHROPIC_API_KEY',
)


def env_path() -> Path:
    return Path(settings.BASE_DIR) / '.env'


def _mask(value: str) -> str:
    value = (value or '').strip()
    if not value:
        return ''
    if len(value) <= 8:
        return '••••••••'
    return f'{value[:4]}…{value[-4:]}'


def _read_env_file(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.is_file():
        return data
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, _, value = line.partition('=')
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        data[key] = value
    return data


def _write_env_file(path: Path, updates: dict[str, str]) -> None:
    """Merge updates into .env, preserving unrelated lines and comments."""
    path.parent.mkdir(parents=True, exist_ok=True)
    existing_lines: list[str] = []
    if path.is_file():
        existing_lines = path.read_text(encoding='utf-8').splitlines()

    seen: set[str] = set()
    out: list[str] = []
    for raw in existing_lines:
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

    text = '\n'.join(out).rstrip() + '\n'
    path.write_text(text, encoding='utf-8')


def apply_keys_to_runtime(keys: dict[str, str]) -> None:
    """Keep os.environ and django settings in sync after a Settings save."""
    for name, value in keys.items():
        os.environ[name] = value
        setattr(settings, name, value)


def key_status() -> dict:
    """Public status: configured flags + masks, never full secrets."""
    file_vals = _read_env_file(env_path())
    status = {}
    for name in KEY_NAMES:
        value = (os.environ.get(name) or file_vals.get(name) or getattr(settings, name, '') or '').strip()
        status[name] = {
            'configured': bool(value),
            'masked': _mask(value) if value else '',
        }
    all_ready = all(status[n]['configured'] for n in KEY_NAMES)
    return {
        'keys': status,
        'all_configured': all_ready,
        'desktop': bool(getattr(settings, 'DESKTOP_MODE', False)),
        'desktop_user_id': str(getattr(settings, 'DESKTOP_USER_ID', '') or ''),
    }


def save_keys(payload: dict) -> dict:
    """
    Update keys from a Settings POST body.
    Empty string clears a key. Omitted / whitespace-only with 'leave' semantics:
    only keys present in payload are changed.
    """
    updates: dict[str, str] = {}
    for name in KEY_NAMES:
        if name not in payload:
            continue
        raw = payload.get(name)
        if raw is None:
            continue
        value = str(raw).strip()
        # Ignore masked placeholders accidentally re-submitted.
        if '…' in value or value.startswith('••••'):
            continue
        updates[name] = value

    if not updates:
        return key_status()

    # Validate rough shape (avoid writing garbage).
    for name, value in updates.items():
        if value and not re.match(r'^[\w\-.=+/]+$', value):
            raise ValueError(f'{name} looks invalid. Paste the key exactly as shown by the provider.')

    _write_env_file(env_path(), updates)
    apply_keys_to_runtime(updates)
    return key_status()
