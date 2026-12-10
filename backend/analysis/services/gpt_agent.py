# analysis/services/gpt_agent.py — GPT-based credibility analysis agent.
# This is the only active agent in MVP. It sends the article text to OpenAI
# and receives back a structured JSON credibility assessment.

import json

from django.conf import settings  # Access OPENAI_API_KEY and OPENAI_MODEL from settings
from openai import OpenAI


# SYSTEM_PROMPT is the instruction set given to GPT at the start of every request.
# It defines GPT's role, output format, and scoring rules.
# Keeping it as a module-level constant means it's defined once and reused on every call.
SYSTEM_PROMPT = """You are TruthLens, an expert system for the structural analysis of misinformation and propaganda.

ANALYTICAL MANDATE:
- BEYOND STYLE: Do not be fooled by a professional tone. A "well-written" article with zero named sources is "Likely False."
- THE SOURCE TEST: Every major factual claim must be trace-able to a specific person, institution, or document. If "sources say" or "experts agree" are used without naming them, the stress_score MUST be above 70.
- LINGUISTIC TRAPS: Identify "Poisoning the Well," "Loaded Questions," and "False Equivalency."
- HEDGING DETECTION: Phrases like "reportedly" or "rumor has it" are deceptive tactics to avoid defamation while spreading rumors. Treat them as indicators of low credibility.

JSON OUTPUT CONTRACT (Return ONLY this object):
{
  "label": "Reliable" | "Potentially Misleading" | "Likely False",
  "stress_score": <int 0-100>,
  "confidence": <int 0-100>,
  "explanation": "<2-4 sentences: explain the logic behind the score, focusing on sourcing and fallacies>",
  "suspicious_claims": ["<claim + why it fails the source test>", ...],
  "risky_phrases": ["<manipulative/vague phrase>", ...],
  "recommendation": "<practical advice for verifying this specific topic>"
}

SCORING GUIDE:
- 0-30: Verifiable, transparent sourcing, no manipulative framing.
- 31-70: Anonymous/weak sourcing, heavy bias, or significant logical gaps.
- 71-100: Fabricated content, manipulative visuals, or direct factual contradictions.

RULES:
- risky_phrases: Focus on words that aim to provoke a visceral reaction rather than an intellectual one.
- explanation: Explicitly name the missing types of evidence (e.g., "The text fails to provide a timestamp or a named witness for its primary claim").
- Ensure valid JSON format for the 'json_object' response type.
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
    usage = getattr(response, 'usage', None)
    result['_usage'] = {
        'input_tokens': getattr(usage, 'prompt_tokens', 0) or 0,
        'output_tokens': getattr(usage, 'completion_tokens', 0) or 0,
        'model': settings.OPENAI_MODEL,
    }
    return result


IMAGE_PROMPT = """You are TruthLens. Conduct an expert credibility review of this image.
- Identify visual logical fallacies (e.g., misleading graphs, cherry-picked data visuals).
- Look for signs of digital manipulation or "shallow fakes" (misattributed quotes in images).
- Assess the credibility of text embedded in the graphic.
- Check for "Confirmation Bias" traps designed for viral sharing.
- A viral ranking that prints a precise percentage for a named institution, cites no dataset, or uses the wrong metric (for example, calling non-completion a dropout rate) is high-risk. Score it about 80-95 and label it Likely False. A story that is only missing a footnote stays in the 31-70 band.

Return ONLY the standardized JSON object. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk misinformation."""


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
    usage = getattr(response, 'usage', None)
    result['_usage'] = {
        'input_tokens': getattr(usage, 'prompt_tokens', 0) or 0,
        'output_tokens': getattr(usage, 'completion_tokens', 0) or 0,
        'model': settings.OPENAI_MODEL,
    }
    return result


FRAME_PROMPT = """These images are time-ordered frames sampled from a single video. Judge the claims visible on screen the same way you judge a photo.
- Identify visual logical fallacies, manipulative graphics, and text overlays.
- Look for signs of digital manipulation or misattributed quotes.
- Assess the credibility of text embedded in the frames.

Return ONLY the standardized JSON object. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk misinformation."""


def analyze_frames(images: list) -> dict:
    """Send every sampled frame in one vision call."""
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    content = [{"type": "text", "text": FRAME_PROMPT}]
    for image_b64, mime_type in images:
        content.append({
            "type": "image_url",
            "image_url": {"url": f'data:{mime_type};base64,{image_b64}'},
        })
    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": content},
        ],
        temperature=0.2,
    )
    result = json.loads(response.choices[0].message.content)
    result['agent'] = 'gpt'
    usage = getattr(response, 'usage', None)
    result['_usage'] = {
        'input_tokens': getattr(usage, 'prompt_tokens', 0) or 0,
        'output_tokens': getattr(usage, 'completion_tokens', 0) or 0,
        'model': settings.OPENAI_MODEL,
    }
    return result


VIDEO_CONTEXT_RULES = """- When the input names a publisher and a title, that publisher is the source of the narration. Do not treat the clip as anonymous, and do not apply the rule that an unnamed source must score above 70.
- Names in the title override a conflicting proper name in the transcript.
- A resemblance to an older photograph is not a face-swap or a misattributed photo unless you cite a URL that says so.
- Include a "sources" array of objects with "title", "url", and "publisher". Use an empty array when you have no http or https link. Do not use Likely False for a manipulation claim without one of those links."""

VIDEO_PROMPT = """This text is the spoken transcript of a user-submitted video. The images are time-ordered frames from that same video. Judge both the spoken claims and what is visible on screen.
- Weigh the transcript and the frames together. A claim can be misleading in speech, on screen, or because the two disagree.
- Identify visual logical fallacies, manipulative graphics, and text overlays.
- Look for signs of digital manipulation or misattributed quotes.
""" + VIDEO_CONTEXT_RULES + """

Return ONLY the standardized JSON object. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk misinformation."""


def analyze_video(text: str, images: list) -> dict:
    """Send the transcript and every sampled frame in one vision call."""
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    content = [{"type": "text", "text": f'{VIDEO_PROMPT}\n\nTranscript:\n{text}'}]
    for image_b64, mime_type in images:
        content.append({
            "type": "image_url",
            "image_url": {"url": f'data:{mime_type};base64,{image_b64}'},
        })
    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": f'{SYSTEM_PROMPT}\n\n{VIDEO_CONTEXT_RULES}'},
            {"role": "user", "content": content},
        ],
        temperature=0.2,
    )
    result = json.loads(response.choices[0].message.content)
    result['agent'] = 'gpt'
    usage = getattr(response, 'usage', None)
    result['_usage'] = {
        'input_tokens': getattr(usage, 'prompt_tokens', 0) or 0,
        'output_tokens': getattr(usage, 'completion_tokens', 0) or 0,
        'model': settings.OPENAI_MODEL,
    }
    return result
