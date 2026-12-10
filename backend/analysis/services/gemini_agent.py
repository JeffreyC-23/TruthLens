# analysis/services/gemini_agent.py — Gemini-based credibility analysis agent.
# Uses the Gemini REST API directly via requests (google-generativeai SDK requires Python 3.9+).

import json

import requests
from django.conf import settings

SYSTEM_PROMPT = """You are TruthLens, a forensic credibility analyst. Your goal is to dissect information to find its factual core or expose its deceptive intent.

DETECTION FRAMEWORK:
1. SOURCE AUDIT: "Reliable" content must have verifiable origins. Vague references like "local forums," "according to reports," or "it is widely believed" are failures of credibility.
2. HEDGING NEUTRALIZATION: Explicitly ignore hedging language. Evaluate the underlying claim as if the hedge wasn't there. If the claim is "allegedly true" but unsupported, it is a high-risk claim.
3. MANIPULATIVE LINGUISTICS: Identify "Loaded Language" (words designed to trigger anger/fear) and "Cognitive Bias" triggers (Confirmation Bias, Sunk Cost Fallacy).
4. FACTUAL CONSISTENCY: Compare claims against established consensus. If a claim contradicts basic science or historical records without extraordinary evidence, it is "Likely False."

JSON OUTPUT CONTRACT (Return ONLY this object):
{
  "label": "Reliable" | "Potentially Misleading" | "Likely False",
  "stress_score": <int 0-100>,
  "confidence": <int 0-100>,
  "explanation": "<2-4 sentences: explain exactly what is unverified or manipulative in the text's structure>",
  "suspicious_claims": ["<unsupported claim + the specific source missing>", ...],
  "risky_phrases": ["<sensationalized/manipulative phrase>", ...],
  "recommendation": "<actionable media literacy tip for the reader>"
}

SCORING GUIDE:
- 0-30: Evidence-based, sourced, and professional.
- 31-70: Speculative, poorly sourced, or uses "Weasel Words."
- 71-100: Demonstrably false, fabricated, or malicious propaganda.

RULES:
- explanation: You MUST cite specific linguistic patterns (e.g., "The article uses an Appeal to Fear to distract from the lack of primary data").
- If the content is too short to judge, default to stress_score 50 and note the ambiguity.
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
    body = response.json()
    meta = body.get('usageMetadata') or {}
    result['_usage'] = {
        'input_tokens': int(meta.get('promptTokenCount') or 0),
        'output_tokens': int(meta.get('candidatesTokenCount') or 0) + int(meta.get('thoughtsTokenCount') or 0),
        'model': settings.GEMINI_MODEL,
    }
    return result


IMAGE_PROMPT = """Perform a TruthLens forensic analysis on this visual media. 
- Scan for out-of-context imagery used to support unverified claims.
- Identify faked digital elements (mismatched shadows, distorted text in screenshots).
- Extract and evaluate any text claims present in the image.
- Determine if the image serves as 'Rage Bait' or intentional misinformation.
- A viral ranking that prints a precise percentage for a named institution, cites no dataset, or uses the wrong metric (for example, calling non-completion a dropout rate) is high-risk. Score it about 80-95 and label it Likely False. A story that is only missing a footnote stays in the 31-70 band.

Return ONLY the standardized JSON object. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk/manipulated."""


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
    body = response.json()
    meta = body.get('usageMetadata') or {}
    result['_usage'] = {
        'input_tokens': int(meta.get('promptTokenCount') or 0),
        'output_tokens': int(meta.get('candidatesTokenCount') or 0) + int(meta.get('thoughtsTokenCount') or 0),
        'model': settings.GEMINI_MODEL,
    }
    return result


FRAME_PROMPT = """These images are time-ordered frames sampled from a single video. Judge the claims visible on screen the same way you judge a photo.
- Scan for out-of-context imagery used to support unverified claims.
- Identify faked digital elements and text claims inside the frames.
- Determine if the frames serve as rage bait or intentional misinformation.

Return ONLY the standardized JSON object. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk/manipulated."""


def analyze_frames(images: list) -> dict:
    """Send every sampled frame in one Gemini request."""
    model = settings.GEMINI_MODEL
    api_key = settings.GEMINI_API_KEY
    url = f'{GEMINI_API_BASE}/{model}:generateContent'
    parts = [{'text': FRAME_PROMPT}]
    for image_b64, mime_type in images:
        parts.append({'inline_data': {'mime_type': mime_type, 'data': image_b64}})
    payload = {
        'system_instruction': {'parts': [{'text': SYSTEM_PROMPT}]},
        'contents': [{'role': 'user', 'parts': parts}],
        'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.2},
    }
    response = requests.post(url, params={'key': api_key}, json=payload, timeout=90)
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
    body = response.json()
    meta = body.get('usageMetadata') or {}
    result['_usage'] = {
        'input_tokens': int(meta.get('promptTokenCount') or 0),
        'output_tokens': int(meta.get('candidatesTokenCount') or 0) + int(meta.get('thoughtsTokenCount') or 0),
        'model': settings.GEMINI_MODEL,
    }
    return result


VIDEO_CONTEXT_RULES = """- When the input names a publisher and a title, that publisher is the source of the narration. Do not treat the clip as anonymous, and do not apply the rule that an unnamed source must score above 70.
- Names in the title override a conflicting proper name in the transcript.
- A resemblance to an older photograph is not a face-swap or a misattributed photo unless you cite a URL that says so.
- Include a "sources" array of objects with "title", "url", and "publisher". Use an empty array when you have no http or https link. Do not use Likely False for a manipulation claim without one of those links."""

VIDEO_PROMPT = """This text is the spoken transcript of a user-submitted video. The images are time-ordered frames from that same video. Judge both the spoken claims and what is visible on screen.
- Weigh the transcript and the frames together. A claim can be misleading in speech, on screen, or because the two disagree.
- Scan for out-of-context imagery and text claims inside the frames.
- Determine if the clip serves as rage bait or intentional misinformation.
""" + VIDEO_CONTEXT_RULES + """

Return ONLY the standardized JSON object. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk/manipulated."""


def analyze_video(text: str, images: list) -> dict:
    """Send the transcript and every sampled frame in one Gemini request."""
    model = settings.GEMINI_MODEL
    api_key = settings.GEMINI_API_KEY
    url = f'{GEMINI_API_BASE}/{model}:generateContent'
    parts = [{'text': f'{VIDEO_PROMPT}\n\nTranscript:\n{text}'}]
    for image_b64, mime_type in images:
        parts.append({'inline_data': {'mime_type': mime_type, 'data': image_b64}})
    payload = {
        'system_instruction': {'parts': [{'text': f'{SYSTEM_PROMPT}\n\n{VIDEO_CONTEXT_RULES}'}]},
        'contents': [{'role': 'user', 'parts': parts}],
        'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.2},
    }
    response = requests.post(url, params={'key': api_key}, json=payload, timeout=90)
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
    body = response.json()
    meta = body.get('usageMetadata') or {}
    result['_usage'] = {
        'input_tokens': int(meta.get('promptTokenCount') or 0),
        'output_tokens': int(meta.get('candidatesTokenCount') or 0) + int(meta.get('thoughtsTokenCount') or 0),
        'model': settings.GEMINI_MODEL,
    }
    return result
