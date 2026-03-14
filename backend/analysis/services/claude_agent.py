# analysis/services/claude_agent.py — Claude-based credibility analysis agent.
# Uses the anthropic SDK, consistent with how GPT uses the openai SDK
# and Gemini uses the google-generativeai SDK.

import json

import anthropic
from django.conf import settings


SYSTEM_PROMPT = """You are TruthLens, a misinformation detection system. Your job is to identify whether an article spreads false or misleading information to readers.

CRITICAL FOCUS: Evaluate the CLAIMS being made in the article, not the article's writing style.
- An article that discusses a rumor or conspiracy without refuting it with verified sources IS spreading misinformation.
- Hedging language ("allegedly", "some say", "rumor has it") does NOT make unverified claims credible — it is a common misinformation technique.
- An article is only "Reliable" if its core claims are supported by named, verifiable sources (official institutions, peer-reviewed studies, credentialed experts on record).
- A debunking article is "Reliable" ONLY if it explicitly and clearly refutes the false claim with verified evidence. If it merely describes the rumor and how it spread, treat it as spreading the rumor.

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
- stress_score 0-30:  core claims are backed by named, verifiable sources — article is credible
- stress_score 31-70: claims are partially sourced or rely on anonymous/weak sources
- stress_score 71-100: claims are unverified, fabricated, or based on screenshots/social media alone

Rules:
- suspicious_claims: up to 5 specific claims from the text that lack verified sourcing
- risky_phrases: up to 8 short phrases that are emotionally manipulative, vague, or designed to make unverified claims seem plausible
- explanation: identify the specific claims being made and explain whether they are verified — name the missing sources
- If the text is too short or ambiguous to analyze confidently, set stress_score to 50 and note the limitation in explanation.
"""


def analyze(text: str) -> dict:
    """
    Send article text to Claude via the anthropic SDK and return a structured credibility result.
    Called by the orchestrator. Returns a plain Python dict.
    """
    # Create a fresh Anthropic client using the API key from Django settings (loaded from .env).
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    message = client.messages.create(
        model=settings.ANTHROPIC_MODEL,  # e.g. "claude-haiku-4-5-20251001", set in .env or base.py
        max_tokens=1024,
        temperature=0.2,  # Low temperature = more consistent, less creative/random output
        system=SYSTEM_PROMPT,
        messages=[
            # User message contains the actual article text to analyze.
            {'role': 'user', 'content': f'Analyze this article:\n\n{text}'},
        ],
    )

    # Claude sometimes wraps its response in a markdown code block (```json ... ```)
    # even when instructed not to. Strip the fences before parsing.
    text = message.content[0].text.strip()
    if text.startswith('```'):
        # Remove opening fence (```json or ```) and closing fence (```)
        text = text.split('\n', 1)[-1]       # drop the ```json line
        text = text.rsplit('```', 1)[0]      # drop the trailing ```

    # Parse the JSON string from Claude's response into a Python dict.
    result = json.loads(text.strip())

    # Tag the result so we know which agent produced it.
    result['agent'] = 'claude'
    return result


IMAGE_PROMPT = """Analyze this image for credibility and misinformation. The image may be a screenshot of an article, a meme, an infographic, or other visual content. Assess whether it spreads false or misleading information. Return ONLY a valid JSON object with: "label", "stress_score", "confidence", "explanation", "suspicious_claims", "risky_phrases", "recommendation". Use the same scoring guide: 0-30 credible, 31-70 mixed, 71-100 strong misinformation signals."""


def analyze_image(image_b64: str, mime_type: str) -> dict:
    """Send image to Claude vision and return structured credibility result."""
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    message = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=1024,
        temperature=0.2,
        system=SYSTEM_PROMPT,
        messages=[{
            'role': 'user',
            'content': [
                {'type': 'image', 'source': {'type': 'base64', 'media_type': mime_type, 'data': image_b64}},
                {'type': 'text', 'text': IMAGE_PROMPT},
            ],
        }],
    )
    text = message.content[0].text.strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[-1].rsplit('```', 1)[0]
    result = json.loads(text.strip())
    result['agent'] = 'claude'
    return result
