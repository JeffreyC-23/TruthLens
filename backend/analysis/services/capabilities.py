# Whether the server can run photo and video checks.
# The boolean is safe to send to the browser. The key values are not.

from django.conf import settings

_COMMERCIAL_KEY_SETTINGS = (
    'OPENAI_API_KEY',
    'GEMINI_API_KEY',
    'ANTHROPIC_API_KEY',
)

VISION_UNAVAILABLE_MESSAGE = (
    'Photo and video checks need a vision model. '
    'Pasted text and links can still be checked against published fact-checks and Wikipedia.'
)


def vision_available() -> bool:
    """True when at least one commercial vision provider key is configured."""
    return any(
        str(getattr(settings, name, '') or '').strip()
        for name in _COMMERCIAL_KEY_SETTINGS
    )
