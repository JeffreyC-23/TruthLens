# analysis/services/guest_token.py — HMAC-signed guest identity tokens.

import uuid
from datetime import datetime, timezone

from django.conf import settings
from django.core import signing

GUEST_TOKEN_SALT = 'truthlens.guest-token'
# ~1 year in seconds
GUEST_TOKEN_MAX_AGE = 365 * 24 * 60 * 60


def _signer():
    secret = getattr(settings, 'GUEST_TOKEN_SECRET', None) or settings.SECRET_KEY
    return signing.TimestampSigner(key=secret, salt=GUEST_TOKEN_SALT)


def mint_guest_token(guest_id: uuid.UUID | None = None) -> tuple[str, uuid.UUID, datetime]:
    """Return (token, guest_id, expires_at UTC)."""
    gid = guest_id or uuid.uuid4()
    token = _signer().sign(str(gid))
    expires_at = datetime.now(timezone.utc).timestamp() + GUEST_TOKEN_MAX_AGE
    expires = datetime.fromtimestamp(expires_at, tz=timezone.utc)
    return token, gid, expires


def verify_guest_token(token: str) -> uuid.UUID:
    """
    Verify and return guest_id.
    Raises signing.BadSignature / SignatureExpired on failure.
    """
    raw = _signer().unsign(token, max_age=GUEST_TOKEN_MAX_AGE)
    return uuid.UUID(str(raw))
