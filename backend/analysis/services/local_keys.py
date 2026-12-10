"""Read/write AI API keys and desktop prefs in the local backend/.env file."""

from __future__ import annotations

import os
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings

KEY_NAMES = (
    'OPENAI_API_KEY',
    'GEMINI_API_KEY',
    'ANTHROPIC_API_KEY',
)

DISPLAY_NAME_KEY = 'DESKTOP_DISPLAY_NAME'

CREDIT_KEYS = {
    'openai': 'CREDITS_OPENAI_USD',
    'gemini': 'CREDITS_GEMINI_USD',
    'claude': 'CREDITS_ANTHROPIC_USD',
}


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
        if hasattr(settings, name) or name in KEY_NAMES:
            setattr(settings, name, value)


def _display_name(file_vals: dict[str, str] | None = None) -> str:
    vals = file_vals if file_vals is not None else _read_env_file(env_path())
    return (
        os.environ.get(DISPLAY_NAME_KEY)
        or vals.get(DISPLAY_NAME_KEY)
        or ''
    ).strip()


def _credits(file_vals: dict[str, str] | None = None) -> dict[str, str]:
    vals = file_vals if file_vals is not None else _read_env_file(env_path())
    out = {}
    for provider, env_key in CREDIT_KEYS.items():
        raw = (os.environ.get(env_key) or vals.get(env_key) or '').strip()
        out[provider] = raw
    return out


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
    name = _display_name(file_vals)
    return {
        'keys': status,
        'all_configured': all_ready,
        'desktop': bool(getattr(settings, 'DESKTOP_MODE', False)),
        'desktop_user_id': str(getattr(settings, 'DESKTOP_USER_ID', '') or ''),
        'display_name': name,
        'credits': _credits(file_vals),
    }


def save_keys(payload: dict) -> dict:
    """
    Update keys / display name / credits from a Settings body.
    Only keys present in payload are changed.
    """
    updates: dict[str, str] = {}
    for name in KEY_NAMES:
        if name not in payload:
            continue
        raw = payload.get(name)
        if raw is None:
            continue
        value = str(raw).strip()
        if '…' in value or value.startswith('••••'):
            continue
        updates[name] = value

    if DISPLAY_NAME_KEY in payload or 'display_name' in payload:
        raw = payload.get(DISPLAY_NAME_KEY, payload.get('display_name'))
        if raw is not None:
            name = str(raw).strip()[:80]
            if re.search(r'[\r\n]', name):
                raise ValueError('Display name cannot contain line breaks.')
            updates[DISPLAY_NAME_KEY] = name

    credits_payload = payload.get('credits')
    if isinstance(credits_payload, dict):
        for provider, env_key in CREDIT_KEYS.items():
            if provider not in credits_payload:
                continue
            raw = str(credits_payload.get(provider) or '').strip()
            if raw == '':
                updates[env_key] = ''
                continue
            try:
                amount = Decimal(raw)
            except (InvalidOperation, ValueError) as exc:
                raise ValueError(f'Credits for {provider} must be a number.') from exc
            if amount < 0 or amount > Decimal('1000000'):
                raise ValueError(f'Credits for {provider} look invalid.')
            updates[env_key] = str(amount.quantize(Decimal('0.01')))

    if not updates:
        return key_status()

    for name, value in updates.items():
        if name in KEY_NAMES and value and not re.match(r'^[\w\-.=+/]+$', value):
            raise ValueError(f'{name} looks invalid. Paste the key exactly as shown by the provider.')

    _write_env_file(env_path(), updates)
    apply_keys_to_runtime(updates)
    return key_status()
