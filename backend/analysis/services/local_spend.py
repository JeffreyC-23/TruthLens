"""Aggregate TruthLens-estimated spend from local UsageEvent rows."""

from __future__ import annotations

from decimal import Decimal

from analysis.models import UsageEvent
from analysis.services.local_keys import _credits
from analysis.services.pricing import cost_for_usage

PROVIDER_LABELS = {
    'gpt': 'OpenAI',
    'openai': 'OpenAI',
    'gemini': 'Google Gemini',
    'claude': 'Anthropic Claude',
    'anthropic': 'Anthropic Claude',
}

BILLING_LINKS = {
    'openai': 'https://platform.openai.com/settings/organization/billing',
    'gemini': 'https://aistudio.google.com/',
    'claude': 'https://console.anthropic.com/settings/billing',
}


def _normalize_provider(key: str) -> str:
    k = (key or '').strip().lower()
    if k in ('gpt', 'openai'):
        return 'openai'
    if k in ('gemini', 'google'):
        return 'gemini'
    if k in ('claude', 'anthropic'):
        return 'claude'
    return k or 'other'


def _money(value: Decimal | float | str | None) -> str:
    try:
        return f'{Decimal(value or 0).quantize(Decimal("0.000001"))}'
    except Exception:
        return '0.000000'


def spend_summary(limit_recent: int = 25) -> dict:
    events = list(
        UsageEvent.objects.filter(status=UsageEvent.STATUS_SUCCESS)
        .order_by('-created_at')[:500]
    )

    by_provider: dict[str, dict] = {
        'openai': {'spent_usd': Decimal('0'), 'tokens_input': 0, 'tokens_output': 0, 'requests': 0},
        'gemini': {'spent_usd': Decimal('0'), 'tokens_input': 0, 'tokens_output': 0, 'requests': 0},
        'claude': {'spent_usd': Decimal('0'), 'tokens_input': 0, 'tokens_output': 0, 'requests': 0},
    }
    total = Decimal('0')

    for event in events:
        event_cost = Decimal(event.estimated_cost_usd or 0)
        total += event_cost
        breakdown = event.provider_breakdown or {}
        if isinstance(breakdown, dict) and breakdown:
            used_any = False
            for raw_key, entry in breakdown.items():
                if not isinstance(entry, dict):
                    continue
                provider = _normalize_provider(raw_key)
                if provider not in by_provider:
                    continue
                tin = int(entry.get('input_tokens') or 0)
                tout = int(entry.get('output_tokens') or 0)
                model = entry.get('model') or ''
                piece = cost_for_usage(model, tin, tout)
                by_provider[provider]['spent_usd'] += piece
                by_provider[provider]['tokens_input'] += tin
                by_provider[provider]['tokens_output'] += tout
                by_provider[provider]['requests'] += 1
                used_any = True
            if not used_any and event_cost:
                # Fallback: attribute whole event cost nowhere specific.
                pass
        elif event_cost:
            pass

    credits = _credits()
    providers_out = []
    for key in ('openai', 'gemini', 'claude'):
        row = by_provider[key]
        spent = row['spent_usd']
        credit_raw = credits.get(key) or ''
        remaining = None
        if credit_raw != '':
            try:
                remaining = (Decimal(credit_raw) - spent).quantize(Decimal('0.01'))
            except Exception:
                remaining = None
        providers_out.append({
            'id': key,
            'label': PROVIDER_LABELS.get(key, key),
            'spent_usd': _money(spent),
            'tokens_input': row['tokens_input'],
            'tokens_output': row['tokens_output'],
            'requests': row['requests'],
            'credits_usd': credit_raw,
            'remaining_usd': None if remaining is None else str(remaining),
            'billing_url': BILLING_LINKS[key],
        })

    recent = []
    for event in events[:limit_recent]:
        recent.append({
            'id': str(event.id),
            'endpoint': event.endpoint,
            'status': event.status,
            'estimated_cost_usd': _money(event.estimated_cost_usd),
            'tokens_input': event.tokens_input,
            'tokens_output': event.tokens_output,
            'created_at': event.created_at.isoformat(),
        })

    return {
        'total_spent_usd': _money(total),
        'request_count': len(events),
        'providers': providers_out,
        'recent': recent,
        'note': (
            'Amounts are TruthLens estimates from token usage and public list prices. '
            'Providers do not expose live prepaid balances through normal API keys — '
            'enter credits you loaded for an estimate, or open the billing links for the real balance.'
        ),
    }
