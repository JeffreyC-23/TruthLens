# analysis/services/quota.py — Resolve actor identity and enforce daily analyze quotas.

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from django.conf import settings
from django.core import signing
from rest_framework.exceptions import AuthenticationFailed

from analysis.models import UsageEvent
from analysis.services.guest_token import verify_guest_token
from analysis.services.usage import client_ip, hash_ip


@dataclass
class Actor:
    user_id: UUID | None = None
    guest_id: UUID | None = None
    email: str = ''
    ip_hash: str = ''
    is_authenticated: bool = False

    @property
    def daily_limit(self) -> int:
        if self.is_authenticated:
            return int(settings.USER_DAILY_ANALYZE_LIMIT)
        return int(settings.GUEST_DAILY_ANALYZE_LIMIT)


def _utc_day_bounds(now: datetime | None = None) -> tuple[datetime, datetime]:
    now = now or datetime.now(timezone.utc)
    start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    return start, end


def _counted_statuses():
    return [UsageEvent.STATUS_SUCCESS, UsageEvent.STATUS_ERROR]


def count_today_for_user(user_id: UUID) -> int:
    start, end = _utc_day_bounds()
    return UsageEvent.objects.filter(
        user_id=user_id,
        created_at__gte=start,
        created_at__lt=end,
        status__in=_counted_statuses(),
    ).count()


def count_today_for_guest(guest_id: UUID) -> int:
    start, end = _utc_day_bounds()
    return UsageEvent.objects.filter(
        guest_id=guest_id,
        created_at__gte=start,
        created_at__lt=end,
        status__in=_counted_statuses(),
    ).count()


def count_today_for_ip(ip_hash: str) -> int:
    if not ip_hash:
        return 0
    start, end = _utc_day_bounds()
    return UsageEvent.objects.filter(
        ip_hash=ip_hash,
        created_at__gte=start,
        created_at__lt=end,
        status__in=_counted_statuses(),
    ).count()


def resets_at_utc() -> datetime:
    start, end = _utc_day_bounds()
    return end


def resolve_actor(request) -> Actor:
    """
    Signed-in JWT wins. Otherwise require a valid X-Guest-Token.
    """
    ip = client_ip(request)
    ip_h = hash_ip(ip)
    user = getattr(request, 'user', None)
    if user is not None and getattr(user, 'is_authenticated', False):
        try:
            uid = UUID(str(user.id))
        except (ValueError, TypeError) as exc:
            raise AuthenticationFailed('Invalid user identity.') from exc
        return Actor(
            user_id=uid,
            email=getattr(user, 'email', '') or '',
            ip_hash=ip_h,
            is_authenticated=True,
        )

    header = (request.META.get('HTTP_X_GUEST_TOKEN') or '').strip()
    if not header:
        raise AuthenticationFailed(
            'Guest token required. Call POST /api/guest/session/ first.'
        )
    try:
        guest_id = verify_guest_token(header)
    except signing.SignatureExpired as exc:
        raise AuthenticationFailed('Guest token expired. Request a new session.') from exc
    except (signing.BadSignature, ValueError, TypeError) as exc:
        raise AuthenticationFailed('Invalid guest token.') from exc

    return Actor(guest_id=guest_id, ip_hash=ip_h, is_authenticated=False)


def quota_snapshot(actor: Actor) -> dict:
    if actor.is_authenticated and actor.user_id:
        used = count_today_for_user(actor.user_id)
    elif actor.guest_id:
        used = count_today_for_guest(actor.guest_id)
    else:
        used = 0
    limit = actor.daily_limit
    return {
        'used': used,
        'limit': limit,
        'remaining': max(0, limit - used),
        'resets_at': resets_at_utc().isoformat().replace('+00:00', 'Z'),
        'identity': 'user' if actor.is_authenticated else 'guest',
    }


class QuotaExceeded(Exception):
    def __init__(self, payload: dict):
        self.payload = payload
        super().__init__(payload.get('error', 'Quota exceeded'))


def enforce_quota(actor: Actor) -> dict:
    """
    Raise QuotaExceeded if identity or IP daily limit is hit.
    Returns quota snapshot when allowed.
    """
    snap = quota_snapshot(actor)
    if snap['used'] >= snap['limit']:
        raise QuotaExceeded({
            'error': (
                'Guest daily limit reached.'
                if not actor.is_authenticated
                else 'Daily analysis limit reached.'
            ),
            'limit': snap['limit'],
            'used': snap['used'],
            'resets_at': snap['resets_at'],
            'hint': (
                'Sign in for a higher daily limit.'
                if not actor.is_authenticated
                else 'Try again after the daily reset (UTC midnight).'
            ),
        })

    ip_used = count_today_for_ip(actor.ip_hash)
    ip_limit = int(settings.IP_DAILY_ANALYZE_LIMIT)
    if actor.ip_hash and ip_used >= ip_limit:
        raise QuotaExceeded({
            'error': 'IP daily analysis limit reached.',
            'limit': ip_limit,
            'used': ip_used,
            'resets_at': snap['resets_at'],
            'hint': 'Try again after the daily reset (UTC midnight).',
        })

    return snap
