"""Conversation titles that name the analyzed content."""

import re
from urllib.parse import urlparse

_GENERIC = {
    'photo analysis',
    'video analysis',
    'new analysis',
    'uploaded image',
    'sampled frames',
    'link analysis',
}

_GENERIC_FILE = re.compile(
    r'^(uploaded image|sampled frames|image|photo|img|screenshot|video-frame|dsc|pxl)[\s_-]*\d*$',
    re.I,
)

_AGENT_PREFIX = re.compile(r'^(?:\[[^\]\n]{1,40}\]\s*)+')
_NEXT_AGENT = re.compile(r'\s+\[[A-Za-z0-9 _-]{1,40}\]\s+')


def clip(text: str, limit: int = 80) -> str:
    """Trim on a word boundary and mark the cut with an ellipsis."""
    clean = re.sub(r'\s+', ' ', (text or '').replace('\n', ' ')).strip().strip('"\'')
    if not clean:
        return ''
    if len(clean) <= limit:
        return clean
    window = clean[: limit - 1]
    cut = window.rfind(' ')
    base = window[:cut] if cut > 24 else window
    base = re.sub(r'[\s.,;:–—\-]+$', '', base)
    return f'{base}…'


def first_sentence(text: str) -> str:
    clean = re.sub(r'\s+', ' ', (text or '').replace('\n', ' ')).strip()
    if not clean:
        return ''
    match = re.search(r'^.*?[.!?](?=\s|$)', clean)
    return (match.group(0) if match else clean).strip()


def _subject_from_consensus(consensus) -> str:
    if not isinstance(consensus, dict):
        return ''
    claims = consensus.get('suspicious_claims') or []
    if isinstance(claims, list):
        for claim in claims:
            text = str(claim or '').strip()
            if text:
                return clip(first_sentence(text))
    explanation = str(consensus.get('explanation') or '')
    explanation = _AGENT_PREFIX.sub('', explanation).strip()
    explanation = _NEXT_AGENT.split(explanation, maxsplit=1)[0]
    sentence = first_sentence(explanation)
    if sentence.lower().strip('.') in {'ok', 'none', 'n/a'}:
        return ''
    return clip(sentence) if sentence else ''


def _subject_from_text(text: str) -> str:
    sentence = first_sentence(text)
    if not sentence or sentence.lower().strip(' .') in _GENERIC:
        return ''
    return clip(sentence)


def _filename_title(name: str) -> str:
    base = re.sub(r'\.[A-Za-z0-9]{1,5}$', '', (name or '').strip())
    base = re.sub(r'[_-]+', ' ', base)
    base = re.sub(r'\s+', ' ', base).strip()
    if not base or _GENERIC_FILE.match(base):
        return ''
    return clip(base)


def hostname(url: str) -> str:
    raw = (url or '').strip()
    if not raw:
        return ''
    try:
        parsed = urlparse(raw if '://' in raw else f'https://{raw}')
    except ValueError:
        return ''
    host = (parsed.hostname or '').lower()
    if host.startswith('www.'):
        host = host[4:]
    return host


def descriptive_title(data: dict) -> str:
    """Name a saved analysis by its subject, not by the input control that sent it."""
    input_type = data.get('input_type') or ''
    content = data.get('content') or ''
    input_url = data.get('input_url') or ''
    page_title = clip(str(data.get('page_title') or ''), 120)
    consensus = data.get('consensus') if isinstance(data.get('consensus'), dict) else {}

    subject = _subject_from_consensus(consensus)
    if input_type == 'url':
        return (subject or page_title or hostname(input_url) or 'Link analysis')[:200]
    if input_type == 'image':
        return (subject or _filename_title(content) or 'Photo analysis')[:200]
    if input_type == 'video':
        return (
            subject
            or _subject_from_text(content)
            or page_title
            or hostname(input_url)
            or 'Video analysis'
        )[:200]
    return (subject or _subject_from_text(content) or 'New analysis')[:200]
