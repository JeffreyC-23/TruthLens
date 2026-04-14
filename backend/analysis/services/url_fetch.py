# Fetches a public URL server-side and returns plain text for analysis.
# Validates host resolution to reduce SSRF risk (private / loopback IPs rejected).

from __future__ import annotations

import ipaddress
import logging
import re
import socket
from html import unescape
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)

MAX_FETCH_BYTES = 2 * 1024 * 1024  # 2 MB raw HTML
REQUEST_TIMEOUT = 20

DEFAULT_HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
        '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 TruthLens/1.0'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}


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


def fetch_page_text(url: str) -> tuple[str | None, str | None]:
    """
    Fetch URL and return extracted text, or (None, user_safe_error).
    Re-checks the final URL after redirects.
    """
    ok, err = assert_public_http_url(url)
    if not ok:
        return None, err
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
                return None, 'Redirect led to a disallowed address.'
            ctype_header = resp.headers.get('Content-Type') or ''
            ctype = ctype_header.split(';')[0].strip().lower()
            raw = b''
            for chunk in resp.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                raw += chunk
                if len(raw) > MAX_FETCH_BYTES:
                    return None, 'Page is too large to analyze.'

            charset = 'utf-8'
            if 'charset=' in ctype_header:
                m = re.search(r'charset=([\w-]+)', ctype_header, re.I)
                if m:
                    charset = m.group(1).strip('"\'') or charset
            try:
                decoded = raw.decode(charset, errors='replace')
            except LookupError:
                decoded = raw.decode('utf-8', errors='replace')

            if ctype and 'html' not in ctype and 'xml' not in ctype:
                return decoded.strip(), None

            return html_to_text(decoded), None
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else None
        if code == 404:
            return None, 'Page not found (404).'
        if code == 403:
            return None, 'Access denied by the website (403).'
        return None, 'Could not load this page. Try pasting the article text instead.'
    except requests.RequestException as e:
        logger.info('URL fetch failed: %s', e)
        return None, 'Could not load this URL. Check the link or try pasting the text instead.'
