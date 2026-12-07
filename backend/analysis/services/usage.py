# analysis/services/usage.py — Persist UsageEvent rows for metering.

import hashlib
import logging
import uuid
from decimal import Decimal

from analysis.models import UsageEvent

logger = logging.getLogger(__name__)


def hash_ip(ip: str) -> str:
    if not ip:
        return ''
    return hashlib.sha256(ip.encode('utf-8')).hexdigest()


def client_ip(request) -> str:
    forwarded = (request.META.get('HTTP_X_FORWARDED_FOR') or '').split(',')[0].strip()
    if forwarded:
        return forwarded
    return (request.META.get('REMOTE_ADDR') or '').strip()


def record_usage_event(
    *,
    actor,
    endpoint: str,
    status: str,
    input_chars: int = 0,
    agents_invoked: int = 0,
    tokens_input: int | None = None,
    tokens_output: int | None = None,
    estimated_cost_usd: Decimal | None = None,
    provider_breakdown: dict | None = None,
    request_id: uuid.UUID | None = None,
    tier: str = UsageEvent.TIER_FULL,
) -> UsageEvent:
    """Write one append-only usage row. Never raises to the caller."""
    try:
        return UsageEvent.objects.create(
            user_id=getattr(actor, 'user_id', None),
            guest_id=getattr(actor, 'guest_id', None),
            email=getattr(actor, 'email', '') or '',
            ip_hash=getattr(actor, 'ip_hash', '') or '',
            endpoint=endpoint,
            status=status,
            tier=tier or UsageEvent.TIER_FULL,
            agents_invoked=agents_invoked,
            input_chars=input_chars,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            estimated_cost_usd=estimated_cost_usd,
            provider_breakdown=provider_breakdown or {},
            request_id=request_id or uuid.uuid4(),
        )
    except Exception:
        logger.exception('Failed to record UsageEvent')
        return None
