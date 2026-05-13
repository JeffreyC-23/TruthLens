from django.conf import settings
from openai import OpenAI

from .base_agent import BaseAgent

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

IMAGE_PROMPT = """You are TruthLens. Conduct an expert credibility review of this image.
- Identify visual logical fallacies (e.g., misleading graphs, cherry-picked data visuals).
- Look for signs of digital manipulation or "shallow fakes" (misattributed quotes in images).
- Assess the credibility of text embedded in the graphic.
- Check for "Confirmation Bias" traps designed for viral sharing.

Return ONLY the standardized JSON object. Use the 0-100 stress_score guide: 0-30 credible, 31-70 mixed, 71-100 high-risk misinformation."""


class GPTAgent(BaseAgent):
    AGENT_NAME = 'gpt'

    def _client(self) -> OpenAI:
        return OpenAI(api_key=settings.OPENAI_API_KEY)

    def _call_text(self, text: str) -> str:
        response = self._client().chat.completions.create(
            model=settings.OPENAI_MODEL,
            response_format={'type': 'json_object'},
            messages=[
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {'role': 'user', 'content': f'Analyze this article:\n\n{text}'},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content

    def _call_image(self, image_b64: str, mime_type: str) -> str:
        data_url = f'data:{mime_type};base64,{image_b64}'
        response = self._client().chat.completions.create(
            model=settings.OPENAI_MODEL,
            response_format={'type': 'json_object'},
            messages=[
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {
                    'role': 'user',
                    'content': [
                        {'type': 'text', 'text': IMAGE_PROMPT},
                        {'type': 'image_url', 'image_url': {'url': data_url}},
                    ],
                },
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content


_agent = GPTAgent()
analyze = _agent.analyze
analyze_image = _agent.analyze_image
