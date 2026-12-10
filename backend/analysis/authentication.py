# analysis/authentication.py — Verify Supabase Auth JWTs (ES256/RS256 via JWKS).

import logging
from functools import lru_cache

import jwt
from django.conf import settings
from jwt import PyJWKClient
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

logger = logging.getLogger(__name__)


def _compute_is_admin(user_id, email, payload) -> bool:
    app_meta = (payload or {}).get('app_metadata') or {}
    if str(app_meta.get('role', '')).lower() == 'admin':
        return True
    email_l = (email or '').strip().lower()
    if email_l and email_l in getattr(settings, 'ADMIN_EMAILS', []):
        return True
    uid = str(user_id or '')
    if uid and uid in getattr(settings, 'ADMIN_USER_IDS', []):
        return True
    return False


class SupabaseUser:
    """Lightweight stand-in for request.user. Identity comes from the JWT `sub` claim."""

    def __init__(self, user_id, email=None, payload=None):
        self.id = user_id
        self.pk = user_id
        self.email = email or ''
        self.payload = payload or {}
        self.is_authenticated = True
        self.is_anonymous = False
        self.is_admin = _compute_is_admin(user_id, self.email, self.payload)

    def __str__(self):
        return str(self.id)


@lru_cache(maxsize=1)
def _jwks_client():
    url = (settings.SUPABASE_URL or '').rstrip('/')
    if not url:
        return None
    return PyJWKClient(f'{url}/auth/v1/.well-known/jwks.json', cache_jwk_set=True, lifespan=600)


def verify_supabase_jwt(token: str) -> dict:
    """Decode and verify a user access token issued by this project's Auth server."""
    supabase_url = (settings.SUPABASE_URL or '').rstrip('/')
    if not supabase_url:
        raise AuthenticationFailed('Authentication is not configured.')

    issuer = f'{supabase_url}/auth/v1'
    algorithms = ['ES256', 'RS256']
    secret = getattr(settings, 'SUPABASE_JWT_SECRET', '') or ''

    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise AuthenticationFailed('Invalid token.') from exc

    alg = header.get('alg', '')
    if alg == 'HS256':
        if not secret:
            raise AuthenticationFailed('Server cannot verify this token.')
        try:
            return jwt.decode(
                token,
                secret,
                algorithms=['HS256'],
                audience='authenticated',
                issuer=issuer,
            )
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed('Invalid or expired token.') from exc

    if alg not in algorithms:
        raise AuthenticationFailed('Unsupported token algorithm.')

    client = _jwks_client()
    if client is None:
        raise AuthenticationFailed('Authentication is not configured.')

    try:
        signing_key = client.get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=algorithms,
            audience='authenticated',
            issuer=issuer,
        )
    except jwt.PyJWTError as exc:
        logger.info('JWT verification failed: %s', exc)
        raise AuthenticationFailed('Invalid or expired token.') from exc


class SupabaseJWTAuthentication(BaseAuthentication):
    """
    Optional Bearer auth. Missing header → anonymous (None).
    Invalid token → 401. Valid token → (SupabaseUser, token).
    """

    def authenticate(self, request):
        header = request.META.get('HTTP_AUTHORIZATION', '') or ''
        if not header:
            return None
        parts = header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return None
        token = parts[1].strip()
        if not token:
            return None

        payload = verify_supabase_jwt(token)
        user_id = payload.get('sub')
        if not user_id:
            raise AuthenticationFailed('Token missing subject.')
        return (SupabaseUser(user_id, payload.get('email'), payload), token)

    def authenticate_header(self, request):
        return 'Bearer'


class LocalDesktopAuthentication(BaseAuthentication):
    """
    Desktop release mode: treat every local request as the stable DESKTOP_USER_ID
    so conversation history works without Supabase.
    """

    def authenticate(self, request):
        if not getattr(settings, 'DESKTOP_MODE', False):
            return None
        user_id = (getattr(settings, 'DESKTOP_USER_ID', '') or '').strip()
        if not user_id:
            return None
        return (
            SupabaseUser(
                user_id,
                'local@truthlens',
                {'app_metadata': {}, 'desktop': True},
            ),
            'desktop',
        )

    def authenticate_header(self, request):
        return 'Desktop'
