# analysis/services/quota.py — Resolve actor identity and enforce daily analyze quotas.

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from django.conf import settings
from django.core import signing
from rest_framework.exceptions import AuthenticationFailed

from analysis.models import AccountHold, UsageEvent
from analysis.services.capabilities import vision_available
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


PAUSE_MESSAGE = 'Analysis is paused because of continuous use. An admin can resume it.'


def count_today_for_user(user_id: UUID) -> int:
    """Full checks only. Free Evidence checks do not consume the daily allowance."""
    start, end = _utc_day_bounds()
    return UsageEvent.objects.filter(
        user_id=user_id,
        created_at__gte=start,
        created_at__lt=end,
        status__in=_counted_statuses(),
        tier=UsageEvent.TIER_FULL,
    ).count()


def count_today_for_guest(guest_id: UUID) -> int:
    """Full checks only. Free Evidence checks do not consume the guest allowance of 2."""
    start, end = _utc_day_bounds()
    return UsageEvent.objects.filter(
        guest_id=guest_id,
        created_at__gte=start,
        created_at__lt=end,
        status__in=_counted_statuses(),
        tier=UsageEvent.TIER_FULL,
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


def _subject_lookup(actor: Actor) -> dict | None:
    if actor.is_authenticated and actor.user_id:
        return {'user_id': actor.user_id}
    if actor.guest_id:
        return {'guest_id': actor.guest_id}
    return None


def _hold_for(actor: Actor, *, status: str | None = None) -> AccountHold | None:
    lookup = _subject_lookup(actor)
    if not lookup:
        return None
    qs = AccountHold.objects.filter(**lookup)
    if status:
        qs = qs.filter(status=status)
    return qs.first()


def request_tier(actor: Actor) -> str:
    """Guests fall back to the Evidence agent after today's full checks, or when no commercial key is set.

    Signed-in users stay on the full path until their own daily limit.
    """
    if actor.is_authenticated:
        return UsageEvent.TIER_FULL
    if not vision_available():
        return UsageEvent.TIER_FREE
    used = count_today_for_guest(actor.guest_id) if actor.guest_id else 0
    if used >= int(settings.GUEST_DAILY_ANALYZE_LIMIT):
        return UsageEvent.TIER_FREE
    return UsageEvent.TIER_FULL


def guest_media_limited(actor: Actor) -> bool:
    """Photo and video need a full check. Guests who used today's two stay on text and links."""
    return (
        not actor.is_authenticated
        and vision_available()
        and request_tier(actor) == UsageEvent.TIER_FREE
    )


def pause_subject(*, user_id: UUID | None = None, guest_id: UUID | None = None, automatic: bool) -> AccountHold:
    lookup = {'user_id': user_id} if user_id else {'guest_id': guest_id}
    hold = AccountHold.objects.filter(**lookup).first()
    if hold is None:
        return AccountHold.objects.create(
            user_id=user_id,
            guest_id=guest_id,
            status=AccountHold.STATUS_PAUSED,
            automatic=automatic,
        )
    if hold.status == AccountHold.STATUS_PAUSED:
        return hold
    hold.status = AccountHold.STATUS_PAUSED
    hold.automatic = automatic
    hold.save(update_fields=['status', 'automatic'])
    return hold


def resume_subject(*, user_id: UUID | None = None, guest_id: UUID | None = None) -> None:
    """Clear a pause. The row stays active so this burst window does not immediately pause them again."""
    lookup = {'user_id': user_id} if user_id else {'guest_id': guest_id}
    AccountHold.objects.filter(**lookup).update(
        status=AccountHold.STATUS_ACTIVE,
        automatic=False,
        released_at=datetime.now(timezone.utc),
    )


def _recent_successes(actor: Actor) -> int:
    lookup = _subject_lookup(actor)
    if not lookup:
        return 0
    window = int(getattr(settings, 'BURST_WINDOW_SECONDS', 600))
    since = datetime.now(timezone.utc) - timedelta(seconds=window)
    active = _hold_for(actor, status=AccountHold.STATUS_ACTIVE)
    if active and active.released_at and active.released_at > since:
        since = active.released_at
    return UsageEvent.objects.filter(
        status=UsageEvent.STATUS_SUCCESS,
        created_at__gte=since,
        **lookup,
    ).count()


def _raise_if_paused(actor: Actor) -> None:
    if _hold_for(actor, status=AccountHold.STATUS_PAUSED) is not None:
        raise QuotaExceeded(_pause_payload())
    limit = int(getattr(settings, 'BURST_ANALYZE_LIMIT', 8))
    if _recent_successes(actor) < limit:
        return
    if actor.is_authenticated and actor.user_id:
        pause_subject(user_id=actor.user_id, automatic=True)
    elif actor.guest_id:
        pause_subject(guest_id=actor.guest_id, automatic=True)
    else:
        return
    raise QuotaExceeded(_pause_payload())


def _pause_payload() -> dict:
    return {
        'error': PAUSE_MESSAGE,
        'paused': True,
        'hint': 'An admin can resume this account from the usage dashboard.',
    }


def quota_snapshot(actor: Actor) -> dict:
    if actor.is_authenticated and actor.user_id:
        used = count_today_for_user(actor.user_id)
    elif actor.guest_id:
        used = count_today_for_guest(actor.guest_id)
    else:
        used = 0
    limit = actor.daily_limit
    full_remaining = max(0, limit - used)
    paused = _hold_for(actor, status=AccountHold.STATUS_PAUSED) is not None
    if (not actor.is_authenticated) and full_remaining <= 0:
        mode = 'free_check'
    else:
        mode = 'full'
    return {
        'used': used,
        'limit': limit,
        'remaining': full_remaining,
        'full_remaining': full_remaining,
        'resets_at': resets_at_utc().isoformat().replace('+00:00', 'Z'),
        'identity': 'user' if actor.is_authenticated else 'guest',
        'mode': mode,
        'paused': paused,
        'vision': vision_available() and mode == 'full' and not paused,
    }


class QuotaExceeded(Exception):
    def __init__(self, payload: dict):
        self.payload = payload
        super().__init__(payload.get('error', 'Quota exceeded'))


def enforce_quota(actor: Actor, tier: str = UsageEvent.TIER_FULL) -> dict:
    """
    Raise QuotaExceeded if the account is paused or a daily limit is hit.

    Free checks skip the guest full-check allowance. They still stop for a
    pause or the shared IP limit. Signed-in users never take the free tier.
    """
    _raise_if_paused(actor)
    snap = quota_snapshot(actor)
    if tier == UsageEvent.TIER_FULL and snap['used'] >= snap['limit']:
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
