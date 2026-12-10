# analysis/services/evidence_agent.py — Keyless credibility check.
#
# Extracts a few checkable sentences and looks them up in the Google Fact Check
# Tools API (optional project key) and Wikipedia. It does not call a commercial
# LLM and it does not crawl the open web. Callers get the same verdict shape
# as the other agents, plus a sources list.

from __future__ import annotations

import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

MAX_CLAIMS = 5
REQUEST_TIMEOUT = 6
FACT_CHECK_URL = 'https://factchecktools.googleapis.com/v1alpha1/claims:search'
WIKIPEDIA_URL = 'https://en.wikipedia.org/w/api.php'
USER_AGENT = 'TruthLens/1.0 (student project; fact-check citations)'

_SENTENCE_SPLIT = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9"“])')
_REPORTING = re.compile(
    r'\b(said|says|claimed|claims|reported|reports|according to|announced|confirmed|told|stated)\b',
    re.I,
)
_NUMBER = re.compile(r'\d')
_NAME = re.compile(r'\s[A-Z][a-z]{2,}')
_WORD = re.compile(r"[a-z0-9']+")
_TAG = re.compile(r'<[^>]+>')
_YEAR = re.compile(r'\b\d{4}\b')
_DISPUTE = re.compile(
    r'\b(hoax|fake|faked|false|fabricat\w*|debunk\w*|never|myth|rumour|rumor|staged|photoshop)\b',
    re.I,
)

_STOPWORDS = frozenset({
    'that', 'this', 'with', 'from', 'have', 'been', 'were', 'they', 'their',
    'about', 'into', 'after', 'before', 'would', 'could', 'should', 'which',
    'while', 'where', 'when', 'what', 'your', 'just', 'than', 'then', 'also',
    'more', 'most', 'some', 'such', 'only', 'over', 'under', 'again', 'being',
    'other', 'said', 'says', 'will', 'there', 'these', 'those',
})

# Phrases that push a reader toward a reaction instead of a source.
LOADED_PHRASES = (
    "you won't believe",
    "they don't want you to know",
    "what they won't tell you",
    "doctors hate",
    "mainstream media",
    "sources say",
    "experts agree",
    "rumor has it",
    "bombshell",
    "cover-up",
    "must watch",
    "the truth about",
    "wake up",
    "shocking",
    "reportedly",
    "secretly",
    "some people say",
)

# Checked after the more specific phrases so "half true" is not treated as true.
_UNVERIFIED_RATINGS = (
    'unproven',
    'unverified',
    'insufficient',
    'not enough evidence',
    'no evidence',
)
_CONTRADICTED_RATINGS = (
    'half true',
    'half-true',
    'mixture',
    'mixed',
    'misleading',
    'mostly false',
    'not true',
    'pants on fire',
    'false',
    'fake',
    'incorrect',
    'debunk',
    'fabricat',
    'pinocchio',
)
_SUPPORTED_RATINGS = (
    'mostly true',
    'true',
    'correct',
    'accurate',
)


def extract_claims(text: str, limit: int = MAX_CLAIMS) -> list[str]:
    """Return up to `limit` sentences that look checkable, in rank order."""
    sentences = _split_sentences(text)
    ranked = []
    for index, sentence in enumerate(sentences):
        if not 40 <= len(sentence) <= 320:
            continue
        score = _claim_score(sentence)
        if score > 0:
            ranked.append((score, index, sentence))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    claims = _unique_sentences(sentence for _, _, sentence in ranked)
    if not claims:
        fallback = [sentence for sentence in sentences if len(sentence) >= 40]
        fallback.sort(key=len, reverse=True)
        claims = _unique_sentences(sentence[:320] for sentence in fallback)
    return claims[:limit]


def classify_rating(textual_rating: str) -> str:
    """Map a fact-checker's textual rating to supported, contradicted, or unverified."""
    rating = (textual_rating or '').strip().lower()
    if not rating:
        return 'unverified'
    if any(token in rating for token in _UNVERIFIED_RATINGS):
        return 'unverified'
    if any(token in rating for token in _CONTRADICTED_RATINGS):
        return 'contradicted'
    if any(token in rating for token in _SUPPORTED_RATINGS):
        return 'supported'
    return 'unverified'


def score_claims(verdicts: list[str]) -> tuple[int, int, str]:
    """Turn per-claim verdicts into a stress score, confidence, and label.

    An article whose claims are all unverified stays in the middle of the
    scale with low confidence. Support pulls the score down. A contradiction
    pulls it up. The label thresholds match the other agents: 0-30 reliable,
    31-70 potentially misleading, 71-100 likely false.
    """
    contradicted = sum(verdict == 'contradicted' for verdict in verdicts)
    supported = sum(verdict == 'supported' for verdict in verdicts)
    total = len(verdicts)

    if total == 0 or (contradicted == 0 and supported == 0):
        return 55, 30, 'Potentially Misleading'

    stress = 55 + round((contradicted * 40 - supported * 40) / total)
    stress = max(0, min(100, stress))
    confidence = round(35 + 55 * ((contradicted + supported) / total))
    confidence = max(25, min(90, confidence))

    if stress <= 30:
        label = 'Reliable'
    elif stress <= 70:
        label = 'Potentially Misleading'
    else:
        label = 'Likely False'
    return stress, confidence, label


def find_risky_phrases(text: str) -> list[str]:
    """Return loaded-language phrases that appear in the article, capped at 8."""
    haystack = _normalize(text)
    found = []
    for phrase in LOADED_PHRASES:
        index = haystack.find(phrase)
        if index >= 0:
            found.append((index, phrase))
    found.sort(key=lambda item: item[0])
    unique = []
    seen = set()
    for _, phrase in found:
        if phrase in seen:
            continue
        seen.add(phrase)
        unique.append(phrase)
        if len(unique) == 8:
            break
    return unique


def build_evidence_result(checks: list[dict], risky_phrases: list[str] | None = None) -> dict:
    """Merge claim lookups into the shared agent JSON, including sources."""
    phrases = list(risky_phrases or [])
    verdicts = [check.get('verdict') or 'unverified' for check in checks]
    stress, confidence, label = score_claims(verdicts)
    contradicted = sum(verdict == 'contradicted' for verdict in verdicts)
    supported = sum(verdict == 'supported' for verdict in verdicts)
    if contradicted == 0 and phrases:
        stress = min(70, stress + min(10, 3 * len(phrases)))
        if stress <= 30:
            label = 'Reliable'
        elif stress <= 70:
            label = 'Potentially Misleading'
        else:
            label = 'Likely False'

    return {
        'agent': 'evidence',
        'label': label,
        'stress_score': stress,
        'confidence': confidence,
        'explanation': _explanation(checks),
        'suspicious_claims': _suspicious_claims(checks),
        'risky_phrases': phrases[:8],
        'recommendation': _recommendation(checks),
        'sources': _flatten_sources(checks),
        'counts_toward_score': (supported + contradicted) > 0,
    }


def analyze(text: str) -> dict:
    """Look up checkable claims and return a TruthLens verdict. Never raises for a lookup miss."""
    claims = extract_claims(text or '')
    phrases = find_risky_phrases(text or '')
    checks = _check_claims(claims)
    return build_evidence_result(checks, phrases)


def _check_claims(claims: list[str]) -> list[dict]:
    if not claims:
        return []
    checks = []
    with ThreadPoolExecutor(max_workers=min(MAX_CLAIMS, len(claims))) as pool:
        futures = {pool.submit(_check_claim, claim): claim for claim in claims}
        for future in as_completed(futures):
            claim = futures[future]
            try:
                checks.append(future.result())
            except Exception as exc:
                logger.info('Evidence lookup failed for a claim: %s', exc)
                checks.append({'claim': claim, 'verdict': 'unverified', 'sources': []})
    order = {claim: index for index, claim in enumerate(claims)}
    checks.sort(key=lambda row: order.get(row.get('claim'), 0))
    return checks


def _check_claim(claim: str) -> dict:
    fact_sources = _search_fact_checks(claim)
    wiki_sources = _search_wikipedia(claim)
    verdict = _claim_verdict(fact_sources)
    # A fact-check that rates the claim false still wins. Otherwise a Wikipedia
    # article whose intro contains the same facts can support the claim.
    if verdict != 'contradicted' and any(source.get('verdict') == 'supported' for source in wiki_sources):
        verdict = 'supported'
    sources = []
    for source in fact_sources[:2]:
        sources.append({**source, 'claim': claim})
    for source in wiki_sources[:1]:
        sources.append({**source, 'claim': claim})
    return {'claim': claim, 'verdict': verdict, 'sources': sources}


def _claim_verdict(fact_sources: list[dict]) -> str:
    verdicts = [source.get('verdict') for source in fact_sources]
    if 'contradicted' in verdicts:
        return 'contradicted'
    if 'supported' in verdicts:
        return 'supported'
    return 'unverified'


def _search_fact_checks(claim: str) -> list[dict]:
    api_key = str(getattr(settings, 'FACT_CHECK_API_KEY', '') or '').strip()
    if not api_key:
        return []
    try:
        payload = _get_json(FACT_CHECK_URL, {
            'query': claim[:200],
            'key': api_key,
            'languageCode': 'en',
            'pageSize': 3,
        })
    except Exception as exc:
        logger.info('Fact Check Tools lookup failed: %s', exc)
        return []

    sources = []
    for item in payload.get('claims') or []:
        claim_text = item.get('text') or ''
        for review in item.get('claimReview') or []:
            title = review.get('title') or claim_text or 'Fact check'
            if not (_related(claim, claim_text) or _related(claim, title)):
                continue
            url = review.get('url') or ''
            if not url.startswith(('http://', 'https://')):
                continue
            publisher = review.get('publisher') or {}
            rating = review.get('textualRating') or ''
            sources.append({
                'title': title,
                'url': url,
                'publisher': publisher.get('name') or publisher.get('site') or 'Fact check',
                'rating': rating,
                'verdict': classify_rating(rating),
            })
    return sources


_PROPER_NAME = re.compile(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){2,}\b')


def _wikipedia_query(claim: str) -> str:
    """Search the named subject when the claim has one, not the whole sentence."""
    names = _PROPER_NAME.findall(claim or '')
    if names:
        return max(names, key=len)
    return (claim or '')[:200]


def _title_matches_subject(title: str, subject: str) -> bool:
    """A page counts only when its title is about the claim's named subject."""
    if not subject:
        return True
    if subject.lower() in (title or '').lower():
        return True
    shared = _significant_words(subject) & _significant_words(title)
    return len(shared) >= min(2, len(_significant_words(subject)))


def _search_wikipedia(claim: str) -> list[dict]:
    subject = _wikipedia_query(claim)
    named = bool(_PROPER_NAME.findall(claim or ''))
    try:
        payload = _get_json(
            WIKIPEDIA_URL,
            {
                'action': 'query',
                'list': 'search',
                'srsearch': subject[:200],
                'format': 'json',
                'srlimit': 2,
                'utf8': 1,
            },
            headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'},
        )
    except Exception as exc:
        logger.info('Wikipedia lookup failed: %s', exc)
        return []

    sources = []
    for hit in (payload.get('query') or {}).get('search') or []:
        title = (hit.get('title') or '').strip()
        snippet = _TAG.sub(' ', hit.get('snippet') or '')
        if not title or (named and not _title_matches_subject(title, subject)):
            continue
        if not _related(claim, f'{title} {snippet}'):
            continue
        extract = _wikipedia_extract(title)
        reference = f'{title} {snippet} {extract}'
        corroborated = _reference_covers(claim, reference)
        slug = quote(title.replace(' ', '_'), safe="()'")
        sources.append({
            'title': title,
            'url': f'https://en.wikipedia.org/wiki/{slug}',
            'publisher': 'Wikipedia',
            'rating': 'Agrees with the main facts' if corroborated else '',
            'verdict': 'supported' if corroborated else 'unverified',
        })
        if corroborated:
            break
    return sources


def _wikipedia_extract(title: str) -> str:
    """Return the plain-text introduction for a Wikipedia page."""
    try:
        payload = _get_json(
            WIKIPEDIA_URL,
            {
                'action': 'query',
                'prop': 'extracts',
                'exintro': '1',
                'explaintext': '1',
                'redirects': '1',
                'titles': title,
                'format': 'json',
            },
            headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'},
        )
    except Exception as exc:
        logger.info('Wikipedia extract failed: %s', exc)
        return ''
    pages = (payload.get('query') or {}).get('pages') or {}
    for page in pages.values():
        if isinstance(page, dict) and not page.get('missing'):
            return page.get('extract') or ''
    return ''


def _reference_covers(claim: str, reference: str) -> bool:
    """True when a reference states the claim's year and most of its distinctive words.

    A dispute word in the claim, such as "hoax" or "fake", blocks support unless
    the reference uses that word too. Sharing a topic is not enough.
    """
    if _DISPUTE.search(claim) and not _DISPUTE.search(reference):
        return False
    claim_words = _significant_words(claim)
    reference_words = _significant_words(reference)
    if len(claim_words) < 4:
        return False
    overlap = claim_words & reference_words
    if len(overlap) < 4 or len(overlap) / len(claim_words) < 0.55:
        return False
    years = set(_YEAR.findall(claim))
    if years and not years.issubset(set(_YEAR.findall(reference))):
        return False
    return True


def _get_json(url: str, params: dict, headers: dict | None = None) -> dict:
    response = requests.get(url, params=params, headers=headers, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        return {}
    return payload


def _split_sentences(text: str) -> list[str]:
    sentences = []
    for block in re.split(r'\n+', text or ''):
        block = ' '.join(block.split())
        if not block:
            continue
        sentences.extend(part.strip() for part in _SENTENCE_SPLIT.split(block) if part.strip())
    return sentences


def _claim_score(sentence: str) -> int:
    score = 0
    if _NUMBER.search(sentence):
        score += 2
    if _REPORTING.search(sentence):
        score += 2
    if _NAME.search(sentence):
        score += 1
    return score


def _unique_sentences(sentences) -> list[str]:
    unique = []
    seen = set()
    for sentence in sentences:
        cleaned = ' '.join(sentence.split())
        key = cleaned.lower()
        if not cleaned or key in seen:
            continue
        seen.add(key)
        unique.append(cleaned)
    return unique


def _significant_words(text: str) -> set[str]:
    return {
        word for word in _WORD.findall(_normalize(text))
        if len(word) > 3 and word not in _STOPWORDS
    }


def _related(claim: str, other: str) -> bool:
    """Require shared content words so a loose search hit is not treated as a verdict."""
    claim_words = _significant_words(claim)
    other_words = _significant_words(other)
    if not claim_words or not other_words:
        return False
    overlap = claim_words & other_words
    if len(overlap) >= 2:
        return True
    return len(overlap) == 1 and len(claim_words) == 1


def _normalize(text: str) -> str:
    return (text or '').lower().replace('’', "'").replace('‘', "'")


def _explanation(checks: list[dict]) -> str:
    total = len(checks)
    if total == 0:
        return (
            'The article did not contain sentences that could be checked against '
            'published fact-checks. This result is based on wording only, not a factual review.'
        )
    contradicted = sum(check.get('verdict') == 'contradicted' for check in checks)
    supported = sum(check.get('verdict') == 'supported' for check in checks)
    unverified = total - contradicted - supported
    claim_noun = 'claim' if total == 1 else 'claims'
    if contradicted == 0 and supported == 0:
        if total == 1:
            lead = 'The checkable claim did not match a published fact-check. '
        else:
            lead = f'None of the {total} checkable claims matched a published fact-check. '
        return (
            lead
            + 'The score reflects missing corroboration, not a confirmed falsehood. '
            + 'Wikipedia links are references to read, not a verdict.'
        )
    wiki_supported = sum(_supported_by_wikipedia(check) for check in checks)
    fact_supported = supported - wiki_supported
    parts = []
    if contradicted:
        parts.append(
            f'{contradicted} of {total} checkable {claim_noun} matched a fact-check '
            'rated false or misleading'
        )
    if fact_supported:
        parts.append(f'{fact_supported} of {total} matched a fact-check rated true')
    if wiki_supported:
        if total == 1 and wiki_supported == 1:
            parts.append('Wikipedia agrees with the main facts in this claim')
        else:
            parts.append(
                f'Wikipedia agrees with the main facts in {wiki_supported} of {total} '
                f'checkable {claim_noun}'
            )
    if unverified:
        parts.append(f'{unverified} had no matching fact-check')
    return 'Published sources were searched for this article. ' + '; '.join(parts) + '.'


def _supported_by_wikipedia(check: dict) -> bool:
    if check.get('verdict') != 'supported':
        return False
    sources = check.get('sources') or []
    fact_supported = any(
        source.get('verdict') == 'supported' and source.get('publisher') != 'Wikipedia'
        for source in sources
    )
    wiki_supported = any(
        source.get('verdict') == 'supported' and source.get('publisher') == 'Wikipedia'
        for source in sources
    )
    return wiki_supported and not fact_supported


def _recommendation(checks: list[dict]) -> str:
    verdicts = [check.get('verdict') for check in checks]
    if 'contradicted' in verdicts:
        return 'Read the linked fact-checks before sharing this article.'
    if 'supported' in verdicts and 'unverified' not in verdicts and any(
        _supported_by_wikipedia(check) for check in checks
    ) and not any(
        check.get('verdict') == 'supported' and not _supported_by_wikipedia(check)
        for check in checks
    ):
        return 'A Wikipedia article agrees with the main facts. Read it for the surrounding context.'
    if 'supported' in verdicts and 'unverified' not in verdicts:
        return (
            'The matched fact-checks support the claims that were found. '
            'Read the cited sources for the original context.'
        )
    if 'supported' in verdicts:
        return (
            'Some claims match supporting fact-checks and others were not reviewed. '
            'Read the cited sources before treating the article as confirmed.'
        )
    return (
        'Look up the specific claims with a fact-checking organization. '
        'No matching published review was found.'
    )


def _suspicious_claims(checks: list[dict]) -> list[str]:
    lines = []
    for check in checks:
        if check.get('verdict') != 'contradicted':
            continue
        publisher = ''
        for source in check.get('sources') or []:
            if source.get('verdict') == 'contradicted' and source.get('publisher'):
                publisher = source['publisher']
                break
        if publisher:
            lines.append(f"{check.get('claim')} — contradicted by {publisher}")
        else:
            lines.append(f"{check.get('claim')} — contradicted by a published fact-check")
    for check in checks:
        if check.get('verdict') == 'unverified' and check.get('claim'):
            lines.append(f"{check.get('claim')} — no matching fact-check was found")
    return lines[:5]


def _flatten_sources(checks: list[dict]) -> list[dict]:
    sources = []
    seen = set()
    for check in checks:
        for source in check.get('sources') or []:
            url = str(source.get('url') or '').strip()
            if not url.startswith(('http://', 'https://')) or url in seen:
                continue
            seen.add(url)
            sources.append({
                'title': source.get('title') or url,
                'url': url,
                'publisher': source.get('publisher') or '',
                'claim': source.get('claim') or check.get('claim') or '',
                'verdict': source.get('verdict') or 'unverified',
                'rating': source.get('rating') or '',
            })
            if len(sources) == 8:
                return sources
    return sources
