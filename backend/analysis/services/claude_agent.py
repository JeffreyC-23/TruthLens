import anthropic
from django.conf import settings

from .base_agent import BaseAgent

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

IMAGE_PROMPT = """You are TruthLens. Analyze this image (screenshot, meme, or graphic) for misinformation.
1. Check for 'Engagement Bait' text overlays.
2. Look for UI inconsistencies that suggest a faked screenshot (e.g., mismatched fonts in social media posts).
3. Identify claims made in text within the image that lack a verifiable source.
4. Evaluate if the visual context is likely being used to mislead or provoke an emotional response.

Return ONLY the standardized JSON object defined in the system prompt. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk/faked."""


class ClaudeAgent(BaseAgent):
    AGENT_NAME = 'claude'

    def _client(self) -> anthropic.Anthropic:
        return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    def _call_text(self, text: str) -> str:
        message = self._client().messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=1024,
            temperature=0.2,
            system=SYSTEM_PROMPT,
            messages=[{'role': 'user', 'content': f'Analyze this article:\n\n{text}'}],
        )
        return message.content[0].text

    def _call_image(self, image_b64: str, mime_type: str) -> str:
        message = self._client().messages.create(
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
        return message.content[0].text


_agent = ClaudeAgent()
analyze = _agent.analyze
analyze_image = _agent.analyze_image
