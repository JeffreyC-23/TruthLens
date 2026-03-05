"""
TruthLens ML / Analysis pipeline (placeholder).
Replace with real models: credibility, claim/fallacy detection, phrase highlighting, source score.
"""
import re
from typing import Optional
from urllib.parse import urlparse


def _fetch_url_text(url: str) -> str:
    """Fetch URL and return plain text. Placeholder: add requests + BeautifulSoup."""
    # TODO: requests.get(url), BeautifulSoup or readability, extract text
    return f"[Fetched text from {url}]"


def run_analysis(text: Optional[str] = None, url: Optional[str] = None) -> dict:
    """
    Run full analysis on article text or URL.
    Returns: confidence_score, risky_phrases, claims, fallacies, source_credibility.
    """
    if url and not text:
        text = _fetch_url_text(url)
    if not text:
        return {
            "confidence_score": 0,
            "risky_phrases": [],
            "claims": [],
            "fallacies": [],
            "source_credibility": 0,
            "error": "No text to analyze",
        }

    # Placeholder: replace with real models
    confidence_score = _credibility_score_placeholder(text)
    risky_phrases = _highlight_phrases_placeholder(text)
    claims, fallacies = _claims_fallacies_placeholder(text)
    source_credibility = get_source_credibility(url)["score"] if url else 0.5

    return {
        "confidence_score": confidence_score,
        "risky_phrases": risky_phrases,
        "claims": claims,
        "fallacies": fallacies,
        "source_credibility": source_credibility,
        "text_preview": text[:500] + "..." if len(text) > 500 else text,
    }


def _credibility_score_placeholder(text: str) -> float:
    """Placeholder: replace with real credibility / fake-news model."""
    # Dummy: length-based for demo
    return min(0.95, 0.3 + 0.01 * min(len(text.split()), 50))


def _highlight_phrases_placeholder(text: str) -> list:
    """Placeholder: return risky phrase spans. Replace with model attention or NER."""
    risky = []
    # Simple: look for all-caps or quoted phrases
    for m in re.finditer(r"\b[A-Z][A-Z\s]{2,}\b|\"[^\"]+\"", text):
        risky.append({"text": m.group(), "score": 0.7, "start": m.start(), "end": m.end()})
    return risky[:10]


def _claims_fallacies_placeholder(text: str) -> tuple:
    """Placeholder: return lists of claims and fallacies. Replace with real models."""
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    claims = [{"text": s, "type": "claim"} for s in sentences[:3]]
    fallacies = []
    return claims, fallacies


def get_source_credibility(url: str) -> dict:
    """Return source credibility score for URL (domain-based placeholder)."""
    try:
        parsed = urlparse(url)
        domain = (parsed.netloc or "").lower()
    except Exception:
        domain = ""
    # Placeholder: use curated list or a small classifier
    known_good = ["reuters.com", "apnews.com", "bbc.com", "npr.org"]
    known_bad = ["example-fake.net"]
    if any(g in domain for g in known_good):
        score = 0.9
    elif any(b in domain for b in known_bad):
        score = 0.2
    else:
        score = 0.5
    return {"url": url, "domain": domain, "score": score}
