"""Turn subtitle files into plain text without calling a language model."""

from __future__ import annotations

import re
import shutil
import subprocess
from html import unescape
from pathlib import Path

_TIMESTAMP_RE = re.compile(
    r'^\d{1,2}:\d{2}:\d{2}[.,]\d{3}\s+-->\s+\d{1,2}:\d{2}:\d{2}[.,]\d{3}.*$'
)
_CUE_ID_RE = re.compile(r'^\d+$')
_TAG_RE = re.compile(r'<[^>]+>')
_SPACE_RE = re.compile(r'\s+')

_SKIP_PREFIXES = ('WEBVTT', 'NOTE', 'STYLE', 'REGION', 'Kind:', 'Language:')


def captions_to_text(raw: str) -> str:
    """
    Drop timestamps, cue ids, and WebVTT markup.

    YouTube auto-captions repeat a growing line in every cue. A cue that is
    fully contained in the next cue is dropped so only the completed line stays.
    """
    if not raw:
        return ''

    cues: list[str] = []
    buffer: list[str] = []

    def flush() -> None:
        text = _SPACE_RE.sub(' ', ' '.join(buffer)).strip()
        buffer.clear()
        if text:
            cues.append(text)

    for line in raw.splitlines():
        stripped = line.strip().lstrip('\ufeff')
        if not stripped:
            flush()
            continue
        if stripped.startswith(_SKIP_PREFIXES) or stripped == '-->':
            continue
        if _TIMESTAMP_RE.match(stripped) or _CUE_ID_RE.match(stripped):
            continue
        cleaned = _TAG_RE.sub('', stripped)
        cleaned = unescape(cleaned).strip()
        if cleaned:
            buffer.append(cleaned)
    flush()

    kept: list[str] = []
    for index, cue in enumerate(cues):
        nxt = cues[index + 1] if index + 1 < len(cues) else ''
        if nxt and cue in nxt:
            continue
        if kept and kept[-1] == cue:
            continue
        kept.append(cue)
    return _SPACE_RE.sub(' ', ' '.join(kept)).strip()


def read_embedded_captions(path: Path) -> str:
    """Return the first embedded subtitle stream as SRT, or an empty string."""
    if shutil.which('ffmpeg') is None:
        return ''
    try:
        proc = subprocess.run(
            ['ffmpeg', '-i', str(path), '-map', '0:s:0', '-f', 'srt', '-'],
            capture_output=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ''
    if proc.returncode != 0 or not proc.stdout:
        return ''
    return proc.stdout.decode('utf-8', errors='replace')
