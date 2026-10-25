# analysis/services/followup.py — Single-model follow-up answers (no 3-agent fan-out).

import json
import logging

from django.conf import settings
from openai import OpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are TruthLens, answering a follow-up question about a credibility analysis you already produced.

Rules:
- Use the prior consensus report as the source of truth. Do not invent new agent scores.
- Be concise (2–6 sentences) unless the user asks for more detail.
- If the question requires analyzing new article text, a new URL, or a new image, tell them to start a new analysis instead.
- Do not claim you re-ran GPT, Gemini, and Claude unless that actually happened in this request (it did not).
"""


def answer_followup(question: str, consensus: dict, prior_turns: list) -> str:
    """
    Answer a follow-up using GPT only.
    prior_turns: list of {role, content} for earlier follow-up messages in the thread.
    """
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    consensus_json = json.dumps(consensus, ensure_ascii=False)[:12000]

    messages = [
        {'role': 'system', 'content': SYSTEM_PROMPT},
        {
            'role': 'user',
            'content': (
                'Prior consensus analysis (JSON):\n'
                f'{consensus_json}\n\n'
                'Answer follow-up questions about this analysis only.'
            ),
        },
    ]

    for turn in prior_turns[-12:]:
        role = turn.get('role')
        content = (turn.get('content') or '').strip()
        if role in ('user', 'assistant') and content:
            messages.append({'role': role, 'content': content})

    messages.append({'role': 'user', 'content': question.strip()})

    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=messages,
        temperature=0.3,
        max_tokens=700,
    )
    text = (response.choices[0].message.content or '').strip()
    if not text:
        raise RuntimeError('Empty follow-up response from model.')
    return text
