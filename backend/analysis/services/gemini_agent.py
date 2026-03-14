# analysis/services/gemini_agent.py — Gemini-based credibility analysis agent.
# Uses the Gemini REST API directly via requests (google-generativeai SDK requires Python 3.9+).

import json

import requests
from django.conf import settings

SYSTEM_PROMPT = """You are TruthLens, a misinformation detection system. Your job is to protect readers from false and misleading information.

CRITICAL FOCUS: Evaluate the CLAIMS being made in the article, not the article's writing style.

A "Reliable" verdict requires ALL of the following:
- Named, verifiable sources (specific people, institutions, official documents)
- Claims that can be independently checked
- No major factual assertions that lack evidence

"Potentially Misleading" applies when:
- Key claims rely on anonymous sources, rumors, or unverified documents
- The article speculates without evidence
- Sources are vague ("local forums", "some say", "according to insiders")

"Likely False" applies when:
- Claims contradict known facts
- Sources are fabricated or untraceable
- The article spreads a narrative with no credible basis

IMPORTANT: Hedging language ("allegedly", "some say", "rumor has it", "reportedly") does NOT make unverified claims credible. An article that says "allegedly the government is poisoning water supplies — but we can't confirm this" is still spreading a dangerous claim.

Return ONLY a valid JSON object with these exact fields:
{
  "label": "Reliable" | "Potentially Misleading" | "Likely False",
  "stress_score": <integer 0-100>,
  "confidence": <integer 0-100>,
  "explanation": "<2-4 sentences explaining your assessment>",
  "suspicious_claims": ["<claim>", ...],
  "risky_phrases": ["<phrase>", ...],
  "recommendation": "<one sentence advice for the reader>"
}

Scoring guide:
- stress_score 0-30:  credible, named sources, verifiable claims
- stress_score 31-70: mixed signals, anonymous or weak sourcing
- stress_score 71-100: unverified claims, manipulative framing, likely false

Rules:
- suspicious_claims: up to 5 specific claims from the text that are unsupported, unverifiable, or likely false
- risky_phrases: up to 8 short phrases that are emotionally manipulative, vague, or sensationalized
- explanation: cite SPECIFIC evidence from the text — name the missing sources, identify the unverified claims
- If the text is too short to analyze, set stress_score to 50 and note the limitation.
"""

# v1beta is required — v1 does not support system_instruction or responseMimeType.
GEMINI_API_BASE = 'https://generativelanguage.googleapis.com/v1beta/models'


def analyze(text: str) -> dict:
    """
    Send article text to Gemini via REST API and return a structured credibility result.
    Called by the orchestrator. Returns a plain Python dict.
    """
    model = settings.GEMINI_MODEL
    api_key = settings.GEMINI_API_KEY
    url = f'{GEMINI_API_BASE}/{model}:generateContent'

    payload = {
        'system_instruction': {
            'parts': [{'text': SYSTEM_PROMPT}]
        },
        'contents': [
            {
                'role': 'user',
                'parts': [{'text': f'Analyze this article:\n\n{text}'}],
            }
        ],
        'generationConfig': {
            'responseMimeType': 'application/json',
            'temperature': 0.2,
        },
    }

    response = requests.post(
        url,
        params={'key': api_key},
        json=payload,
        timeout=30,
    )

    try:
        response.raise_for_status()
    except requests.HTTPError:
        error_msg = response.json().get('error', {}).get('message', 'unknown')
        raise requests.HTTPError(
            f'Gemini API error: {response.status_code} {response.reason} — {error_msg}'
        ) from None

    raw_text = response.json()['candidates'][0]['content']['parts'][0]['text'].strip()

    # Strip markdown code fences if the model wraps its response.
    if raw_text.startswith('```'):
        raw_text = raw_text.split('\n', 1)[-1]
        raw_text = raw_text.rsplit('```', 1)[0]

    result = json.loads(raw_text.strip())
    result['agent'] = 'gemini'
    return result


IMAGE_PROMPT = """Analyze this image for credibility and misinformation. The image may be a screenshot of an article, a meme, an infographic, or other visual content. Assess whether it spreads false or misleading information. Return ONLY a valid JSON object with: "label", "stress_score", "confidence", "explanation", "suspicious_claims", "risky_phrases", "recommendation". Use the same scoring guide: 0-30 credible, 31-70 mixed, 71-100 strong misinformation signals."""


def analyze_image(image_b64: str, mime_type: str) -> dict:
    """Send image to Gemini and return structured credibility result."""
    model = settings.GEMINI_MODEL
    api_key = settings.GEMINI_API_KEY
    url = f'{GEMINI_API_BASE}/{model}:generateContent'
    payload = {
        'system_instruction': {'parts': [{'text': SYSTEM_PROMPT}]},
        'contents': [{
            'role': 'user',
            'parts': [
                {'text': IMAGE_PROMPT},
                {'inline_data': {'mime_type': mime_type, 'data': image_b64}},
            ],
        }],
        'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.2},
    }
    response = requests.post(url, params={'key': api_key}, json=payload, timeout=60)
    try:
        response.raise_for_status()
    except requests.HTTPError:
        error_msg = response.json().get('error', {}).get('message', 'unknown')
        raise requests.HTTPError(f'Gemini API error: {response.status_code} {response.reason} — {error_msg}') from None
    raw_text = response.json()['candidates'][0]['content']['parts'][0]['text'].strip()
    if raw_text.startswith('```'):
        raw_text = raw_text.split('\n', 1)[-1].rsplit('```', 1)[0]
    result = json.loads(raw_text.strip())
    result['agent'] = 'gemini'
    return result
