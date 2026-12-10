# analysis/services/orchestrator.py — Routes analysis requests to all active agents.
#
# run_analysis() is the single entry point views.py calls.
# It runs the configured text agents in parallel, then merges their results.
# The view doesn't know or care which agents ran — it just gets a dict back.

from concurrent.futures import ThreadPoolExecutor, as_completed
import os

from django.conf import settings

from .gpt_agent import analyze as gpt_analyze, analyze_image as gpt_analyze_image, analyze_frames as gpt_analyze_frames, analyze_video as gpt_analyze_video
from .gemini_agent import analyze as gemini_analyze, analyze_image as gemini_analyze_image, analyze_frames as gemini_analyze_frames, analyze_video as gemini_analyze_video
from .claude_agent import analyze as claude_analyze, analyze_image as claude_analyze_image, analyze_frames as claude_analyze_frames, analyze_video as claude_analyze_video
from .evidence_agent import analyze as evidence_analyze
from .pricing import estimate_from_breakdown

# Names of the commercial text agents. Used to tell a free check from a mixed verdict.
COMMERCIAL_AGENT_NAMES = {'gpt', 'gemini', 'claude'}

# Label severity order — used to resolve disagreements between agents.
# Higher index = more severe.
LABEL_SEVERITY = ['Reliable', 'Potentially Misleading', 'Likely False']


def _mock_verdict() -> dict:
    """Return a demo result without calling external AI services."""
    return {
        "individual": [{
            "agent": "mock",
            "label": "Potentially Misleading",
            "stress_score": 65,
            "confidence": 0.80,
            "explanation": "Demo-only sample result; this is not a real fact-check.",
            "suspicious_claims": [
                "Example claim requiring independent verification."
            ],
            "risky_phrases": ["unverified claim"],
            "recommendation": "Verify this claim using reliable independent sources."
        }],
        "consensus": {
            "label": "Potentially Misleading",
            "stress_score": 65,
            "confidence": 0.80,
            "explanation": "Demo-only sample result; this is not a real fact-check.",
            "suspicious_claims": [
                "Example claim requiring independent verification."
            ],
            "risky_phrases": ["unverified claim"],
            "recommendation": "Verify this claim using reliable independent sources."
        }
    }


def run_analysis(text: str, include_evidence: bool = True, commercial: bool = True) -> dict:
    """
    Main entry point for credibility analysis (text).

    Runs every configured text agent in parallel. Commercial agents are
    included only when their API key is set and commercial is true. A guest
    who has used today's full checks passes commercial=False so only the
    Evidence agent runs. A caption-only video uses run_analysis_video_text.
    """
    if os.environ.get("TRUTHLENS_MOCK_MODE") == "1":
        return _mock_verdict()

    results = _run_parallel(text, _configured_text_agents(include_evidence, commercial=commercial))
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    return _mark_free_check(_aggregate(results))


def _configured_text_agents(include_evidence: bool = True, commercial: bool = True) -> list:
    """Commercial agents with a key, plus the Evidence agent for text checks.

    The function objects are read when the request runs, so tests can patch them.
    commercial=False leaves the commercial agents out even when keys are set.
    """
    agents = []
    if commercial:
        keyed = (
            (gpt_analyze, 'OPENAI_API_KEY'),
            (gemini_analyze, 'GEMINI_API_KEY'),
            (claude_analyze, 'ANTHROPIC_API_KEY'),
        )
        for agent, setting_name in keyed:
            if str(getattr(settings, setting_name, '') or '').strip():
                agents.append(agent)
    if include_evidence:
        agents.append(evidence_analyze)
    return agents


def _image_agents() -> list:
    return [gpt_analyze_image, gemini_analyze_image, claude_analyze_image]


def _frame_agents() -> list:
    return [gpt_analyze_frames, gemini_analyze_frames, claude_analyze_frames]


def _video_agents() -> list:
    return [gpt_analyze_video, gemini_analyze_video, claude_analyze_video]


def _mark_free_check(payload: dict) -> dict:
    """Flag a result that did not include GPT, Gemini, or Claude."""
    agents = [row.get('agent') for row in payload.get('individual') or []]
    free_only = not any(agent in COMMERCIAL_AGENT_NAMES for agent in agents)
    payload['free_check_only'] = free_only
    consensus = payload.get('consensus')
    if isinstance(consensus, dict):
        consensus['free_check_only'] = free_only
        consensus['agents'] = agents
    return payload


def run_analysis_image(image_b64: str, mime_type: str) -> dict:
    """
    Entry point for image credibility analysis.
    Runs all vision-capable agents in parallel and returns an aggregated verdict.
    """
    if os.environ.get("TRUTHLENS_MOCK_MODE") == "1":
        return _mock_verdict()

    results = _with_claim_evidence(_run_parallel_image(image_b64, mime_type))
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    # Keep the fact-check card even when nothing matched. It does not vote.
    return _aggregate(results, cap_unsourced=False)


def run_analysis_frames(images: list) -> dict:
    """
    Entry point for video frames.

    `images` is a list of (base64, mime_type) pairs. Each agent receives every
    frame in a single vision call. Claims from those agents are looked up the
    same way as a photo. The fact-check card does not vote.
    """
    if os.environ.get("TRUTHLENS_MOCK_MODE") == "1":
        return _mock_verdict()
    if not images:
        raise RuntimeError('No frames to analyze.')

    results = _with_claim_evidence(_run_parallel_frames(images))
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    return _aggregate(results)


def _no_checkable_claims() -> dict:
    """A visible Free Checker card when the models found nothing to look up."""
    return {
        'agent': 'evidence',
        'label': 'Potentially Misleading',
        'stress_score': 55,
        'confidence': 30,
        'explanation': (
            'No checkable claims were found, so published fact-checks and '
            'Wikipedia were not searched.'
        ),
        'suspicious_claims': [],
        'risky_phrases': [],
        'recommendation': (
            'Look up the specific claims with a fact-checking organization. '
            'No matching published review was found.'
        ),
        'sources': [],
        'counts_toward_score': False,
    }


def _with_claim_evidence(results: list) -> list:
    """Attach a fact-check row built from model claims.

    An empty claim list still gets a card. A lookup failure leaves the model
    verdict intact and does not invent a card.
    """
    text = _claim_text(results)
    if not text:
        return results + [_no_checkable_claims()]
    return results + _lookup_evidence(text)


def run_analysis_video_text(text: str) -> dict:
    """Score a caption-only video with the commercial text agents plus evidence."""
    if os.environ.get("TRUTHLENS_MOCK_MODE") == "1":
        return _mock_verdict()

    results = _run_parallel(text, _configured_text_agents(include_evidence=False, commercial=True))
    results.extend(_video_evidence(text))
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    return _mark_free_check(_aggregate(results))


def _lookup_evidence(text: str) -> list:
    """Look up claims. A lookup failure leaves the model verdict intact."""
    import logging
    if not (text or '').strip():
        return []
    try:
        return [evidence_analyze(text)]
    except Exception as exc:
        logging.getLogger(__name__).warning('Evidence agent failed: %s', exc)
        return []


def _video_evidence(text: str) -> list:
    """Look up the transcript. A lookup failure leaves the commercial verdict intact."""
    return _lookup_evidence(text)


def _claim_text(results: list) -> str:
    """Turn vision suspicious claims into lines the fact checker can look up."""
    claims = []
    seen = set()
    for row in results:
        if row.get('agent') == 'evidence':
            continue
        for claim in row.get('suspicious_claims') or []:
            text = ' '.join(str(claim).split())
            key = text.lower()
            if len(text) < 12 or key in seen:
                continue
            seen.add(key)
            if len(text) > 320:
                text = text[:319].rstrip()
            if text[-1] not in '.!?':
                text += '.'
            claims.append(text[:320])
    claims.sort()
    return '\n'.join(claims[:5])


def run_analysis_video(text: str, images: list) -> dict:
    """
    Entry point when a video has both a transcript and sampled frames.

    Each agent receives the transcript and every frame in one call.
    Evidence runs on the transcript and stays visible even when nothing matched.
    It does not vote when a model result is present.
    """
    if os.environ.get("TRUTHLENS_MOCK_MODE") == "1":
        return _mock_verdict()
    if not text or not images:
        raise RuntimeError('Video analysis needs both a transcript and frames.')

    results = _run_parallel_video(text, images)
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    return _aggregate(results)


def _run_parallel_video(text: str, images: list) -> list:
    """Run every video agent, and the evidence lookup, concurrently."""
    agents = _video_agents()
    results = []
    import logging
    logger = logging.getLogger(__name__)
    with ThreadPoolExecutor(max_workers=len(agents) + 1) as pool:
        futures = {
            pool.submit(agent, text, images): getattr(agent, '__name__', 'unknown')
            for agent in agents
        }
        futures[pool.submit(evidence_analyze, text)] = 'evidence'
        for future in as_completed(futures):
            agent_name = futures[future]
            try:
                results.append(future.result())
            except Exception as e:
                logger.warning('Agent %s failed: %s', agent_name, e)
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    return results


def _run_parallel_frames(images: list) -> list:
    """Run every frame agent concurrently. Each call includes the full frame list."""
    agents = _frame_agents()
    results = []
    import logging
    with ThreadPoolExecutor(max_workers=len(agents)) as pool:
        futures = {
            pool.submit(agent, images): getattr(agent, '__name__', 'unknown')
            for agent in agents
        }
        for future in as_completed(futures):
            agent_name = futures[future]
            try:
                results.append(future.result())
            except Exception as e:
                logging.getLogger(__name__).warning('Agent %s failed: %s', agent_name, e)
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    return results


def _run_parallel_image(image_b64: str, mime_type: str) -> list:
    """Run every image agent concurrently."""
    agents = _image_agents()
    results = []
    import logging
    with ThreadPoolExecutor(max_workers=len(agents)) as pool:
        futures = {
            pool.submit(agent, image_b64, mime_type): getattr(agent, '__name__', 'unknown')
            for agent in agents
        }
        for future in as_completed(futures):
            agent_name = futures[future]
            try:
                results.append(future.result())
            except Exception as e:
                logging.getLogger(__name__).warning('Agent %s failed: %s', agent_name, e)
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')
    return results


def _run_parallel(text: str, agents: list) -> list:
    """
    Run every agent concurrently using a thread pool.
    Total time ≈ slowest single agent (not the sum of all agents).
    If an agent fails, it's skipped and the others still return results.
    """
    if not agents:
        raise RuntimeError('No analysis agents are configured.')

    results = []

    # ThreadPoolExecutor spins up one thread per agent and runs them simultaneously.
    with ThreadPoolExecutor(max_workers=len(agents)) as pool:
        # Submit all agent calls at once and map each future back to its agent function.
        futures = {
            pool.submit(agent, text): getattr(agent, '__name__', 'unknown')
            for agent in agents
        }

        for future in as_completed(futures):
            agent_name = futures[future]
            try:
                results.append(future.result())
            except Exception as e:
                # One agent failing doesn't crash the whole request.
                # Log the failure and continue with whichever agents succeeded.
                import logging
                logging.getLogger(__name__).warning(
                    'Agent %s failed: %s', agent_name, e
                )

    # If every agent failed, raise so views.py returns a 500 to the user.
    if not results:
        raise RuntimeError('All analysis agents failed. Cannot produce a result.')

    return results


def _extract_usage(results: list) -> dict:
    breakdown = {}
    cleaned = []
    for r in results:
        row = dict(r)
        usage = row.pop('_usage', None)
        agent = row.get('agent') or 'unknown'
        if isinstance(usage, dict):
            breakdown[agent] = {
                'input_tokens': int(usage.get('input_tokens') or 0),
                'output_tokens': int(usage.get('output_tokens') or 0),
                'model': usage.get('model') or '',
            }
        cleaned.append(row)
    tokens_in, tokens_out, cost = estimate_from_breakdown(breakdown)
    return {
        'individual': cleaned,
        'usage': {
            'provider_breakdown': breakdown,
            'tokens_input': tokens_in,
            'tokens_output': tokens_out,
            'estimated_cost_usd': str(cost),
            'agents_invoked': len(cleaned),
        },
    }


def _stress_value(row: dict) -> float:
    try:
        return float(row.get('stress_score') or 0)
    except (TypeError, ValueError):
        return 0.0


def _has_http_source(row: dict) -> bool:
    for source in row.get('sources') or []:
        if not isinstance(source, dict):
            continue
        url = str(source.get('url') or '').strip()
        if url.startswith(('http://', 'https://')):
            return True
    return False


def _cap_unsourced_high_scores(results: list) -> list:
    """An unsourced score above 70 cannot set Likely False."""
    capped = []
    for row in results:
        if _stress_value(row) > 70 and not _has_http_source(row):
            row['stress_score'] = 70
            if row.get('label') == 'Likely False':
                row['label'] = 'Potentially Misleading'
        capped.append(row)
    return capped


def _aggregate(results: list, *, cap_unsourced: bool = True) -> dict:
    """
    Merge results from multiple agents into a single final verdict.

    The fact-check card stays in `individual` and does not vote. Stress,
    confidence, label, claims, and the recommendation come from GPT, Gemini,
    and Claude. With no model result, the fact check is the whole verdict.

    Strategy:
    - stress_score / confidence: averaged across the model agents
    - label: derived from the averaged stress_score (keeps it consistent with the number)
    - suspicious_claims / risky_phrases: combined, deduplicated, capped at original limits
    - explanation: prefixed with which model agents ran, then joined
    - recommendation: taken from the model with the highest stress_score
    """
    extracted = _extract_usage(results)
    rows = extracted['individual']
    if cap_unsourced:
        rows = _cap_unsourced_high_scores(rows)
    usage = extracted['usage']
    scoring = [row for row in rows if row.get('agent') != 'evidence'] or rows

    # If only one agent returned a result, wrap it in the same shape for consistency.
    if len(scoring) == 1:
        r = scoring[0]
        return {
            'individual': rows,
            'consensus': {
                'label': r.get('label'),
                'stress_score': r.get('stress_score'),
                'confidence': r.get('confidence'),
                'explanation': r.get('explanation'),
                'suspicious_claims': r.get('suspicious_claims', []),
                'risky_phrases': r.get('risky_phrases', []),
                'recommendation': r.get('recommendation'),
                'sources': _collect_sources(scoring),
            },
            'usage': usage,
        }

    results = scoring

    # Average the numeric scores across all agents.
    avg_stress = round(sum(r.get('stress_score', 50) for r in results) / len(results))
    avg_confidence = round(sum(r.get('confidence', 50) for r in results) / len(results))

    # Derive the label from the averaged stress score so label and number always agree.
    # Thresholds match the scoring guide in both agent system prompts.
    if avg_stress <= 30:
        label = 'Reliable'
    elif avg_stress <= 70:
        label = 'Potentially Misleading'
    else:
        label = 'Likely False'

    # Combine claims and phrases from all agents, remove duplicates, apply caps.
    all_claims = []
    all_phrases = []
    for r in results:
        all_claims.extend(r.get('suspicious_claims', []))
        all_phrases.extend(r.get('risky_phrases', []))

    # dict.fromkeys() preserves insertion order while removing exact duplicates.
    unique_claims = list(dict.fromkeys(all_claims))[:5]
    unique_phrases = list(dict.fromkeys(all_phrases))[:8]

    # Build a combined explanation showing each agent's perspective.
    explanations = []
    for r in results:
        agent_name = r.get('agent', 'unknown').upper()
        explanations.append(f"[{agent_name}] {r.get('explanation', '')}")
    combined_explanation = ' '.join(explanations)

    # Use the recommendation from whichever agent was most concerned (highest stress score).
    most_stressed = max(results, key=lambda r: r.get('stress_score', 0))
    recommendation = most_stressed.get('recommendation', '')

    return {
        # individual: each agent's raw result, shown as separate cards in the UI.
        'individual': rows,
        # consensus: the merged verdict from the model agents only.
        'consensus': {
            'label': label,
            'stress_score': avg_stress,
            'confidence': avg_confidence,
            'explanation': combined_explanation,
            'suspicious_claims': unique_claims,
            'risky_phrases': unique_phrases,
            'recommendation': recommendation,
            'sources': _collect_sources(results),
        },
        'usage': usage,
    }


def _collect_sources(results: list) -> list:
    """Merge citation lists from every agent, dropping duplicates and non-http URLs."""
    sources = []
    seen = set()
    for result in results:
        for source in result.get('sources') or []:
            if not isinstance(source, dict):
                continue
            url = str(source.get('url') or '').strip()
            if not url.startswith(('http://', 'https://')) or url in seen:
                continue
            seen.add(url)
            sources.append({
                'title': source.get('title') or url,
                'url': url,
                'publisher': source.get('publisher') or '',
                'claim': source.get('claim') or '',
                'verdict': source.get('verdict') or '',
                'rating': source.get('rating') or '',
            })
            if len(sources) >= 8:
                return sources
    return sources
