# analysis/services/claude_agent.py — Claude-based credibility analysis agent.
# Uses the anthropic SDK, consistent with how GPT uses the openai SDK
# and Gemini uses the google-generativeai SDK.

import json

import anthropic
from django.conf import settings


SYSTEM_PROMPT = """You are TruthLens, an elite misinformation researcher. Your mandate is to protect users by identifying deceptive, unsupported, or manipulative content with clinical precision.

CRITICAL EVALUATION PROTOCOL:
- FOCUS ON VERIFIABILITY: A claim is "Reliable" ONLY if it is attributed to a named, credentialed source (e.g., official government data, peer-reviewed journals, or on-the-record statements from primary experts).
- HEDGING IS A RED FLAG: Treat phrases like "allegedly," "unconfirmed reports," "some say," or "insiders claim" as high-risk markers. They do not grant credibility; they signal an attempt to bypass factual accountability.
- LOGICAL FALLACIES: Actively identify Strawman arguments, Appeal to Authority, False Dichotomies, and Ad Hominem attacks within the text.
- DEBUNKING RIGOR: For content claiming to be a "fact-check," ensure it provides superior evidence to the rumor it refutes. If it merely repeats the rumor without clear, sourced refutation, it is "Potentially Misleading."

JSON OUTPUT CONTRACT (Return ONLY this object):
{
  "label": "Reliable" | "Potentially Misleading" | "Likely False",
  "stress_score": <int 0-100>,
  "confidence": <int 0-100>,
  "explanation": "<2-4 sentences: identify specific missing sources and technical reasons for the verdict>",
  "suspicious_claims": ["<specific claim + reason it is unsupported/fallacious>", ...],
  "risky_phrases": ["<exact phrase + linguistic pattern identified>", ...],
  "recommendation": "<one sentence of actionable media literacy advice>"
}

SCORING GUIDE:
- 0-30: Verifiable primary sources, neutral tone, no logical fallacies.
- 31-70: Anonymous "insider" sourcing, heavy use of hedging, or circular reasoning.
- 71-100: Direct contradiction of known facts, fabricated sources, or extreme emotional manipulation.

RULES:
- suspicious_claims: Max 5. Focus on the core pillars of the article's argument.
- risky_phrases: Max 8. Highlight loaded language and manipulative framing.
- If the text is insufficient for a clear verdict, set stress_score to 50 and explicitly state "Insufficient Data" in the explanation.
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
    usage = getattr(message, 'usage', None)
    result['_usage'] = {
        'input_tokens': getattr(usage, 'input_tokens', 0) or 0,
        'output_tokens': getattr(usage, 'output_tokens', 0) or 0,
        'model': settings.ANTHROPIC_MODEL,
    }
    return result


IMAGE_PROMPT = """You are TruthLens. Analyze this image (screenshot, meme, or graphic) for misinformation. 
1. Check for 'Engagement Bait' text overlays.
2. Look for UI inconsistencies that suggest a faked screenshot (e.g., mismatched fonts in social media posts).
3. Identify claims made in text within the image that lack a verifiable source.
4. Evaluate if the visual context is likely being used to mislead or provoke an emotional response.
5. A viral ranking that prints a precise percentage for a named institution, cites no dataset, or uses the wrong metric (for example, calling non-completion a dropout rate) is high-risk. Score it about 80-95 and label it Likely False. A story that is only missing a footnote stays in the 31-70 band.

Return ONLY the standardized JSON object defined in the system prompt. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk/faked."""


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
    usage = getattr(message, 'usage', None)
    result['_usage'] = {
        'input_tokens': getattr(usage, 'input_tokens', 0) or 0,
        'output_tokens': getattr(usage, 'output_tokens', 0) or 0,
        'model': settings.ANTHROPIC_MODEL,
    }
    return result


FRAME_PROMPT = """These images are time-ordered frames sampled from a single video. Judge the claims visible on screen the same way you judge a photo.
1. Check for engagement-bait text overlays.
2. Look for signs of a faked screenshot or manipulated visual.
3. Identify claims in the frames that lack a verifiable source.
4. Evaluate if the visual context is being used to mislead.

Return ONLY the standardized JSON object defined in the system prompt. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk/faked."""


VIDEO_CONTEXT_RULES = """- When the input names a publisher and a title, that publisher is the source of the narration. Do not treat the clip as anonymous, and do not apply the rule that an unnamed source must score above 70.
- Names in the title override a conflicting proper name in the transcript.
- A resemblance to an older photograph is not a face-swap or a misattributed photo unless you cite a URL that says so.
- Include a "sources" array of objects with "title", "url", and "publisher". Use an empty array when you have no http or https link. Do not use Likely False for a manipulation claim without one of those links."""

VIDEO_PROMPT = """This text is the spoken transcript of a user-submitted video. The images are time-ordered frames from that same video. Judge both the spoken claims and what is visible on screen.
1. Weigh the transcript and the frames together. A claim can be misleading in speech, on screen, or because the two disagree.
2. Check for engagement-bait text overlays and signs of a manipulated visual.
3. Identify claims that lack a verifiable source.
""" + VIDEO_CONTEXT_RULES + """

Return ONLY the standardized JSON object defined in the system prompt. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk/faked."""


def analyze_video(text: str, images: list) -> dict:
    """Send the transcript and every sampled frame in one Claude vision call."""
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    content = [
        {'type': 'image', 'source': {'type': 'base64', 'media_type': mime_type, 'data': image_b64}}
        for image_b64, mime_type in images
    ]
    content.append({'type': 'text', 'text': f'{VIDEO_PROMPT}\n\nTranscript:\n{text}'})
    message = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=1024,
        temperature=0.2,
        system=f'{SYSTEM_PROMPT}\n\n{VIDEO_CONTEXT_RULES}',
        messages=[{'role': 'user', 'content': content}],
    )
    text_out = message.content[0].text.strip()
    if text_out.startswith('```'):
        text_out = text_out.split('\n', 1)[-1].rsplit('```', 1)[0]
    result = json.loads(text_out.strip())
    result['agent'] = 'claude'
    usage = getattr(message, 'usage', None)
    result['_usage'] = {
        'input_tokens': getattr(usage, 'input_tokens', 0) or 0,
        'output_tokens': getattr(usage, 'output_tokens', 0) or 0,
        'model': settings.ANTHROPIC_MODEL,
    }
    return result


def analyze_frames(images: list) -> dict:
    """Send every sampled frame in one Claude vision call."""
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    content = [
        {'type': 'image', 'source': {'type': 'base64', 'media_type': mime_type, 'data': image_b64}}
        for image_b64, mime_type in images
    ]
    content.append({'type': 'text', 'text': FRAME_PROMPT})
    message = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=1024,
        temperature=0.2,
        system=SYSTEM_PROMPT,
        messages=[{'role': 'user', 'content': content}],
    )
    text = message.content[0].text.strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[-1].rsplit('```', 1)[0]
    result = json.loads(text.strip())
    result['agent'] = 'claude'
    usage = getattr(message, 'usage', None)
    result['_usage'] = {
        'input_tokens': getattr(usage, 'input_tokens', 0) or 0,
        'output_tokens': getattr(usage, 'output_tokens', 0) or 0,
        'model': settings.ANTHROPIC_MODEL,
    }
    return result
