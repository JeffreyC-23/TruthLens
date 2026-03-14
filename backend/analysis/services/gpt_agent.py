# analysis/services/gpt_agent.py — GPT-based credibility analysis agent.
# This is the only active agent in MVP. It sends the article text to OpenAI
# and receives back a structured JSON credibility assessment.

import json

from django.conf import settings  # Access OPENAI_API_KEY and OPENAI_MODEL from settings
from openai import OpenAI


# SYSTEM_PROMPT is the instruction set given to GPT at the start of every request.
# It defines GPT's role, output format, and scoring rules.
# Keeping it as a module-level constant means it's defined once and reused on every call.
SYSTEM_PROMPT = """You are TruthLens, an expert credibility analyst specializing in misinformation detection.

Analyze the provided article text for signs of misinformation, bias, weak sourcing, manipulative framing, and unsupported claims.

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
- stress_score 0-30:  article appears credible, well-sourced, measured tone
- stress_score 31-70: mixed signals, some credibility concerns worth noting
- stress_score 71-100: strong signals of misinformation, manipulation, or poor sourcing

Rules:
- suspicious_claims: up to 5 specific claims from the text that appear unsupported, exaggerated, or unverifiable
- risky_phrases: up to 8 short phrases that are emotionally manipulative, vague, or sensationalized
- explanation: explain WHY you reached this verdict using concrete evidence from the text
- Do not assert absolute truth. Focus on credibility signals, sourcing quality, and language patterns.
- If the text is too short or ambiguous to analyze confidently, set stress_score to 50 and note the limitation in explanation.
"""


def analyze(text: str) -> dict:
    """
    Send article text to GPT and return a structured credibility result.
    Called by the orchestrator. Returns a plain Python dict.
    """
    # Create a fresh OpenAI client using the API key from Django settings (loaded from .env).
    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,       # e.g. "gpt-4o", set in .env or base.py
        response_format={"type": "json_object"},  # Forces GPT to return valid JSON every time
        messages=[
            # System message sets GPT's role and output contract for the whole conversation.
            {"role": "system", "content": SYSTEM_PROMPT},
            # User message contains the actual article text to analyze.
            {"role": "user", "content": f"Analyze this article:\n\n{text}"},
        ],
        temperature=0.2,  # Low temperature = more consistent, less creative/random output
    )

    # Parse the JSON string from GPT's response into a Python dict.
    result = json.loads(response.choices[0].message.content)

    # Tag the result so we know which agent produced it.
    # Useful when multi-agent mode is active and we're comparing outputs.
    result['agent'] = 'gpt'
    return result


IMAGE_PROMPT = """Analyze this image for credibility and misinformation. The image may be a screenshot of an article, a meme, an infographic, a social media post, or other visual content. Assess whether it spreads false or misleading information, uses manipulative visuals or text, or appears credible and well-sourced.

Return ONLY a valid JSON object with these exact fields:
{
  "label": "Reliable" | "Potentially Misleading" | "Likely False",
  "stress_score": <integer 0-100>,
  "confidence": <integer 0-100>,
  "explanation": "<2-4 sentences explaining your assessment>",
  "suspicious_claims": ["<claim or element from the image>", ...],
  "risky_phrases": ["<phrase or visual element>", ...],
  "recommendation": "<one sentence advice for the reader>"
}

Use the same scoring guide as for text: 0-30 credible, 31-70 mixed, 71-100 strong misinformation signals."""


def analyze_image(image_b64: str, mime_type: str) -> dict:
    """Send image to GPT vision and return structured credibility result."""
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    data_url = f'data:{mime_type};base64,{image_b64}'
    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": IMAGE_PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            },
        ],
        temperature=0.2,
    )
    result = json.loads(response.choices[0].message.content)
    result['agent'] = 'gpt'
    return result
