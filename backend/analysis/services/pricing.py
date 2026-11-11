# analysis/services/pricing.py — Estimate USD cost from provider token usage.

from decimal import Decimal

from django.conf import settings

# Prices per 1M tokens (input, output). Keep aligned with public list prices.
_MODEL_RATES = {
    'gpt-4o': (Decimal('2.50'), Decimal('10.00')),
    'gpt-4o-mini': (Decimal('0.15'), Decimal('0.60')),
    'gemini-2.5-flash': (Decimal('0.30'), Decimal('2.50')),
    # Introductory price through 2026-12-31. Output includes thinking tokens.
    'gemini-3.8-flash': (Decimal('0.75'), Decimal('3.75')),
    'gemini-1.5-flash': (Decimal('0.075'), Decimal('0.30')),
    'claude-haiku-4-5-20251001': (Decimal('1.00'), Decimal('5.00')),
    'claude-haiku-4-5': (Decimal('1.00'), Decimal('5.00')),
}

_DEFAULT_RATES = (Decimal('1.00'), Decimal('5.00'))


def rates_for_model(model: str) -> tuple[Decimal, Decimal]:
    key = (model or '').strip()
    if key in _MODEL_RATES:
        return _MODEL_RATES[key]
    # Prefix match (e.g. dated Anthropic ids)
    for name, rates in _MODEL_RATES.items():
        if key.startswith(name) or name.startswith(key):
            return rates
    return _DEFAULT_RATES


def cost_for_usage(model: str, input_tokens: int, output_tokens: int) -> Decimal:
    inp_rate, out_rate = rates_for_model(model)
    inp = Decimal(input_tokens or 0) * inp_rate / Decimal(1_000_000)
    out = Decimal(output_tokens or 0) * out_rate / Decimal(1_000_000)
    return (inp + out).quantize(Decimal('0.000001'))


def estimate_from_breakdown(provider_breakdown: dict) -> tuple[int, int, Decimal]:
    """
    provider_breakdown: { agent: { input_tokens, output_tokens, model } }
    Returns (tokens_input, tokens_output, estimated_cost_usd).
    """
    total_in = 0
    total_out = 0
    total_cost = Decimal('0')
    for entry in (provider_breakdown or {}).values():
        if not isinstance(entry, dict):
            continue
        tin = int(entry.get('input_tokens') or 0)
        tout = int(entry.get('output_tokens') or 0)
        model = entry.get('model') or ''
        total_in += tin
        total_out += tout
        total_cost += cost_for_usage(model, tin, tout)
    return total_in, total_out, total_cost.quantize(Decimal('0.000001'))


def default_models() -> dict:
    return {
        'gpt': settings.OPENAI_MODEL,
        'gemini': settings.GEMINI_MODEL,
        'claude': settings.ANTHROPIC_MODEL,
    }
