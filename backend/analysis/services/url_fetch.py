# Fetches a public URL server-side and returns plain text for analysis.
# Validates host resolution to reduce SSRF risk (private / loopback IPs rejected).

from __future__ import annotations

import ipaddress
import json
import logging
import re
import socket
from html import unescape
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)

# News / video article pages often ship multi‑MB HTML (embeds, JSON-LD, scripts).
# We cap download size for memory/DoS safety, then truncate instead of failing for HTML.
MAX_FETCH_BYTES = 6 * 1024 * 1024  # 6 MB raw response
REQUEST_TIMEOUT = 20

DEFAULT_HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
        '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 TruthLens/1.0'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

# JSON-LD subtrees that are almost never substantive article body (nav, site chrome).
_SKIP_JSON_LD_TYPES = frozenset({'BreadcrumbList', 'ItemList', 'SiteNavigationElement'})

_JSON_LD_TEXT_KEYS = frozenset({
    'headline',
    'description',
    'articleBody',
    'alternativeHeadline',
    'abstract',
})

_LD_SCRIPT_RE = re.compile(
    r'<script[^>]*\btype\s*=\s*["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.I | re.DOTALL,
)

_TITLE_RE = re.compile(r'<title[^>]*>([^<]+)</title>', re.I)


def _is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def assert_public_http_url(url: str) -> tuple[bool, str]:
    """Return (ok, error_message)."""
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        return False, 'Only http and https URLs are allowed.'
    host = parsed.hostname
    if not host:
        return False, 'Invalid URL.'
    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        logger.info('URL host resolve failed: %s', e)
        return False, 'Could not resolve the website address.'
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        if _is_blocked_ip(ip):
            return False, 'This URL is not allowed.'
    return True, ''


def html_to_text(html: str) -> str:
    if not html:
        return ''
    text = re.sub(r'(?is)<script[^>]*>.*?</script>', ' ', html)
    text = re.sub(r'(?is)<style[^>]*>.*?</style>', ' ', text)
    text = re.sub(r'(?is)<!--.*?-->', ' ', text)
    text = re.sub(r'(?i)</p\s*>', '\n', text)
    text = re.sub(r'(?i)<br\s*/?>', '\n', text)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = unescape(text)
    text = re.sub(r'[\xa0\t\r\f\v]+', ' ', text)
    text = re.sub(r' +', ' ', text)
    text = re.sub(r'\n\s*\n+', '\n', text)
    return text.strip()


def _json_ld_collect(node: object, out: list[str]) -> None:
    if isinstance(node, dict):
        types = node.get('@type')
        if isinstance(types, str):
            type_set = {types}
        elif isinstance(types, list):
            type_set = {t for t in types if isinstance(t, str)}
        else:
            type_set = set()
        if type_set & _SKIP_JSON_LD_TYPES:
            return
        for key in _JSON_LD_TEXT_KEYS:
            val = node.get(key)
            if isinstance(val, str) and len(val.strip()) > 15:
                out.append(unescape(val.strip()))
        for v in node.values():
            _json_ld_collect(v, out)
    elif isinstance(node, list):
        for item in node:
            _json_ld_collect(item, out)


def _extract_json_ld_text(html: str) -> str:
    parts: list[str] = []
    for m in _LD_SCRIPT_RE.finditer(html):
        raw = m.group(1).strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            logger.debug('Skipping invalid JSON-LD')
            continue
        collected: list[str] = []
        if isinstance(data, dict):
            _json_ld_collect(data, collected)
        elif isinstance(data, list):
            for el in data:
                _json_ld_collect(el, collected)
        seen: set[str] = set()
        for s in collected:
            key = ' '.join(s.split()).lower()
            if key not in seen:
                seen.add(key)
                parts.append(s)
    return '\n\n'.join(parts)


def _meta_tag_content(html: str, attr: str, key: str) -> str | None:
    esc = re.escape(key)
    patterns = (
        rf'<meta\b[^>]*\b{attr}=["\']{esc}["\'][^>]*\bcontent=["\']([^"\']*)["\']',
        rf'<meta\b[^>]*\bcontent=["\']([^"\']*)["\'][^>]*\b{attr}=["\']{esc}["\']',
    )
    for pat in patterns:
        mm = re.search(pat, html, re.I)
        if mm:
            t = unescape(mm.group(1)).strip()
            if t:
                return t
    return None


def _extract_meta_bundle(html: str) -> str:
    lines: list[str] = []
    seen: set[str] = set()
    for attr, key in (
        ('property', 'og:title'),
        ('property', 'og:description'),
        ('name', 'twitter:title'),
        ('name', 'twitter:description'),
        ('name', 'description'),
    ):
        val = _meta_tag_content(html, attr, key)
        if not val or len(val) < 5:
            continue
        norm = ' '.join(val.split()).lower()
        if norm in seen:
            continue
        seen.add(norm)
        lines.append(val)
    return '\n\n'.join(lines)


def _extract_document_title(html: str) -> str | None:
    m = _TITLE_RE.search(html)
    if not m:
        return None
    t = unescape(m.group(1)).strip()
    return t or None


def _merge_structured_and_visible_text(html: str) -> str:
    """
    Many news and video pages put the real headline/summary in JSON-LD or Open Graph
    tags inside <script> and <meta>, while visible HTML is mostly navigation. Strip
    scripts for body text but merge structured fields first so analysis sees them.
    """
    structured_chunks: list[str] = []
    seen_norm: set[str] = set()

    def _add_struct(block: str) -> None:
        block = block.strip()
        if len(block) < 12:
            return
        norm = ' '.join(block.split()).lower()
        if norm in seen_norm:
            return
        seen_norm.add(norm)
        structured_chunks.append(block)

    title = _extract_document_title(html)
    if title:
        _add_struct(title)
    ld = _extract_json_ld_text(html)
    if ld:
        for piece in re.split(r'\n\s*\n+', ld):
            _add_struct(piece)
    meta = _extract_meta_bundle(html)
    if meta:
        for piece in re.split(r'\n\s*\n+', meta):
            _add_struct(piece)

    body = html_to_text(html)
    parts: list[str] = []
    if structured_chunks:
        parts.append(
            'Primary content (page title, JSON-LD, and meta / Open Graph summaries):\n'
            + '\n\n'.join(structured_chunks)
        )
    if body:
        parts.append('Visible page text (may include navigation and UI labels):\n' + body)
    return '\n\n'.join(parts).strip()


def page_headline(html: str) -> str:
    """Article headline from Open Graph, Twitter, or the document title."""
    if not html:
        return ''
    for attr, key in (
        ('property', 'og:title'),
        ('name', 'twitter:title'),
    ):
        val = _meta_tag_content(html, attr, key)
        if val and len(val.strip()) >= 3:
            return ' '.join(val.split())
    title = _extract_document_title(html)
    if not title:
        return ''
    return ' '.join(title.split())


def fetch_page_text(url: str) -> tuple[str | None, str | None, str]:
    """
    Fetch URL and return (text, user_safe_error, page_headline).
    Re-checks the final URL after redirects. Headline is empty when the
    response is not HTML or the page has no title.
    """
    text, err, _headline = _fetch_page_text(url)
    return text, err, _headline


def _fetch_page_text(url: str) -> tuple[str | None, str | None, str]:
    ok, err = assert_public_http_url(url)
    if not ok:
        return None, err, ''
    try:
        with requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            headers=DEFAULT_HEADERS,
            stream=True,
            allow_redirects=True,
        ) as resp:
            resp.raise_for_status()
            final = resp.url
            ok, err = assert_public_http_url(final)
            if not ok:
                return None, 'Redirect led to a disallowed address.', ''
            ctype_header = resp.headers.get('Content-Type') or ''
            ctype = ctype_header.split(';')[0].strip().lower()
            raw = b''
            truncated = False
            for chunk in resp.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                raw += chunk
                if len(raw) > MAX_FETCH_BYTES:
                    raw = raw[:MAX_FETCH_BYTES]
                    truncated = True
                    break

            charset = 'utf-8'
            if 'charset=' in ctype_header:
                m = re.search(r'charset=([\w-]+)', ctype_header, re.I)
                if m:
                    charset = m.group(1).strip('"\'') or charset
            try:
                decoded = raw.decode(charset, errors='replace')
            except LookupError:
                decoded = raw.decode('utf-8', errors='replace')

            looks_markup = (not ctype) or ('html' in ctype) or ('xml' in ctype)
            if truncated and not looks_markup:
                return None, 'This URL returns a very large non-HTML file. Try an article page or paste the text.', ''

            if ctype and 'html' not in ctype and 'xml' not in ctype:
                return decoded.strip(), None, ''

            text = _merge_structured_and_visible_text(decoded)
            if truncated and text:
                logger.info('URL fetch truncated at %s bytes; extracted text length=%s', MAX_FETCH_BYTES, len(text))
            return text, None, page_headline(decoded)
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else None
        if code == 404:
            return None, 'Page not found (404).', ''
        if code == 403:
            return None, 'Access denied by the website (403).', ''
        return None, 'Could not load this page. Try pasting the article text instead.', ''
    except requests.RequestException as e:
        logger.info('URL fetch failed: %s', e)
        return None, 'Could not load this URL. Check the link or try pasting the text instead.', ''
