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
    Evidence agent runs. Video transcripts pass include_evidence=False.
    """
    if os.environ.get("TRUTHLENS_MOCK_MODE") == "1":
        return _mock_verdict()

    results = _run_parallel(text, _configured_text_agents(include_evidence, commercial=commercial))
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

    results = _run_parallel_image(image_b64, mime_type)
    return _aggregate(results)


def run_analysis_frames(images: list) -> dict:
    """
    Entry point for video frames.

    `images` is a list of (base64, mime_type) pairs. Each agent receives every
    frame in a single vision call.
    """
    if os.environ.get("TRUTHLENS_MOCK_MODE") == "1":
        return _mock_verdict()
    if not images:
        raise RuntimeError('No frames to analyze.')

    results = _run_parallel_frames(images)
    return _aggregate(results)


def run_analysis_video(text: str, images: list) -> dict:
    """
    Entry point when a video has both a transcript and sampled frames.

    Each agent receives the transcript and every frame in one call.
    """
    if os.environ.get("TRUTHLENS_MOCK_MODE") == "1":
        return _mock_verdict()
    if not text or not images:
        raise RuntimeError('Video analysis needs both a transcript and frames.')

    results = _run_parallel_video(text, images)
    return _aggregate(results)


def _run_parallel_video(text: str, images: list) -> list:
    """Run every video agent concurrently."""
    agents = _video_agents()
    results = []
    import logging
    with ThreadPoolExecutor(max_workers=len(agents)) as pool:
        futures = {
            pool.submit(agent, text, images): getattr(agent, '__name__', 'unknown')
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


def _aggregate(results: list) -> dict:
    """
    Merge results from multiple agents into a single final verdict.

    Strategy:
    - stress_score / confidence: averaged across all agents
    - label: derived from the averaged stress_score (keeps it consistent with the number)
    - suspicious_claims / risky_phrases: combined, deduplicated, capped at original limits
    - explanation: prefixed with which agents ran, then joined
    - recommendation: taken from the agent with the highest stress_score (most concerned)
    - agents: list of which agents contributed
    """
    extracted = _extract_usage(results)
    results = extracted['individual']
    usage = extracted['usage']

    # If only one agent returned a result, wrap it in the same shape for consistency.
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
                'sources': _collect_sources(results),
            },
            'usage': usage,
        }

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
        'individual': results,
        # consensus: the merged verdict combining all agents.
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
