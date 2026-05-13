import requests
from django.conf import settings

from .base_agent import BaseAgent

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

IMAGE_PROMPT = """Perform a TruthLens forensic analysis on this visual media.
- Scan for out-of-context imagery used to support unverified claims.
- Identify faked digital elements (mismatched shadows, distorted text in screenshots).
- Extract and evaluate any text claims present in the image.
- Determine if the image serves as 'Rage Bait' or intentional misinformation.

Return ONLY the standardized JSON object. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk/manipulated."""

# v1beta is required — v1 does not support system_instruction or responseMimeType.
GEMINI_API_BASE = 'https://generativelanguage.googleapis.com/v1beta/models'


class GeminiAgent(BaseAgent):
    AGENT_NAME = 'gemini'

    def _post(self, payload: dict, timeout: int = 30) -> str:
        model = settings.GEMINI_MODEL
        url = f'{GEMINI_API_BASE}/{model}:generateContent'
        response = requests.post(
            url,
            params={'key': settings.GEMINI_API_KEY},
            json=payload,
            timeout=timeout,
        )
        try:
            response.raise_for_status()
        except requests.HTTPError:
            error_msg = response.json().get('error', {}).get('message', 'unknown')
            raise requests.HTTPError(
                f'Gemini API error: {response.status_code} {response.reason} — {error_msg}'
            ) from None
        return response.json()['candidates'][0]['content']['parts'][0]['text'].strip()

    def _call_text(self, text: str) -> str:
        payload = {
            'system_instruction': {'parts': [{'text': SYSTEM_PROMPT}]},
            'contents': [{'role': 'user', 'parts': [{'text': f'Analyze this article:\n\n{text}'}]}],
            'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.2},
        }
        return self._post(payload, timeout=30)

    def _call_image(self, image_b64: str, mime_type: str) -> str:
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
        return self._post(payload, timeout=60)


_agent = GeminiAgent()
analyze = _agent.analyze
analyze_image = _agent.analyze_image
