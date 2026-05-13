import hashlib
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from django.core.cache import cache

from .gpt_agent import analyze as gpt_analyze, analyze_image as gpt_analyze_image
from .gemini_agent import analyze as gemini_analyze, analyze_image as gemini_analyze_image
from .claude_agent import analyze as claude_analyze, analyze_image as claude_analyze_image

logger = logging.getLogger(__name__)

# Bump PROMPT_VERSION whenever you change any agent's SYSTEM_PROMPT or IMAGE_PROMPT.
# This invalidates all cached verdicts so stale results don't persist for 24 h.
PROMPT_VERSION = 'v1'

# Named agent registries so warning logs show the agent name, not the function name.
AGENTS: dict = {
    'gpt': gpt_analyze,
    'gemini': gemini_analyze,
    'claude': claude_analyze,
}
IMAGE_AGENTS: dict = {
    'gpt': gpt_analyze_image,
    'gemini': gemini_analyze_image,
    'claude': claude_analyze_image,
}

LABEL_SEVERITY = ['Reliable', 'Potentially Misleading', 'Likely False']

_CACHE_TTL = 86400  # 24 hours


def _cache_key(prefix: str, *parts: str) -> str:
    digest = hashlib.sha256(''.join(parts).encode()).hexdigest()
    return f'{prefix}{PROMPT_VERSION}:{digest}'


def run_analysis(text: str) -> dict:
    """Main entry point for text credibility analysis."""
    key = _cache_key('analysis:text:', text.strip())
    cached = cache.get(key)
    if cached is not None:
        return cached
    results = _run_parallel(text)
    verdict = _aggregate(results)
    cache.set(key, verdict, timeout=_CACHE_TTL)
    return verdict


def run_analysis_image(image_b64: str, mime_type: str) -> dict:
    """Entry point for image credibility analysis."""
    key = _cache_key('analysis:image:', mime_type, image_b64)
    cached = cache.get(key)
    if cached is not None:
        return cached
    results = _run_parallel_image(image_b64, mime_type)
    verdict = _aggregate(results)
    cache.set(key, verdict, timeout=_CACHE_TTL)
    return verdict


def _run_parallel(text: str) -> list:
    """Run every text agent concurrently; skip failed agents, raise if all fail."""
    results = []
    with ThreadPoolExecutor(max_workers=len(AGENTS)) as pool:
        futures = {pool.submit(fn, text): name for name, fn in AGENTS.items()}
        for future in as_completed(futures):
            agent_name = futures[future]
            try:
                results.append(future.result())
            except Exception as e:
                logger.warning('Agent %s failed: %s', agent_name, e)
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    return results


def _run_parallel_image(image_b64: str, mime_type: str) -> list:
    """Run every image agent concurrently; skip failed agents, raise if all fail."""
    results = []
    with ThreadPoolExecutor(max_workers=len(IMAGE_AGENTS)) as pool:
        futures = {pool.submit(fn, image_b64, mime_type): name for name, fn in IMAGE_AGENTS.items()}
        for future in as_completed(futures):
            agent_name = futures[future]
            try:
                results.append(future.result())
            except Exception as e:
                logger.warning('Agent %s failed: %s', agent_name, e)
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    return results


def _aggregate(results: list) -> dict:
    """Merge results from multiple agents into a single final verdict."""
    if len(results) == 1:
        r = results[0]
        return {
            'individual': results,
            'consensus': {
                'label': r.get('label'),
                'stress_score': r.get('stress_score'),
                'confidence': r.get('confidence'),
                'explanation': r.get('explanation'),
                'suspicious_claims': r.get('suspicious_claims', []),
                'risky_phrases': r.get('risky_phrases', []),
                'recommendation': r.get('recommendation'),
            },
        }

    avg_stress = round(sum(r.get('stress_score', 50) for r in results) / len(results))
    avg_confidence = round(sum(r.get('confidence', 50) for r in results) / len(results))

    if avg_stress <= 30:
        label = 'Reliable'
    elif avg_stress <= 70:
        label = 'Potentially Misleading'
    else:
        label = 'Likely False'

    all_claims = []
    all_phrases = []
    for r in results:
        all_claims.extend(r.get('suspicious_claims', []))
        all_phrases.extend(r.get('risky_phrases', []))

    unique_claims = list(dict.fromkeys(all_claims))[:5]
    unique_phrases = list(dict.fromkeys(all_phrases))[:8]

    explanations = [
        f"[{r.get('agent', 'unknown').upper()}] {r.get('explanation', '')}"
        for r in results
    ]

    most_stressed = max(results, key=lambda r: r.get('stress_score', 0))

    return {
        'individual': results,
        'consensus': {
            'label': label,
            'stress_score': avg_stress,
            'confidence': avg_confidence,
            'explanation': ' '.join(explanations),
            'suspicious_claims': unique_claims,
            'risky_phrases': unique_phrases,
            'recommendation': most_stressed.get('recommendation', ''),
        },
    }
