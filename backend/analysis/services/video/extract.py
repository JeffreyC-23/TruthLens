"""
Turn an uploaded video or a public video URL into analysis input.

Captions and local Whisper run first and do not call an LLM. When the video
file is available, sampled frames are returned alongside that text.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from analysis.services.url_fetch import assert_public_http_url

from .captions import captions_to_text, read_embedded_captions
from .errors import VideoExtractError
from .frames import probe_duration, sample_frames
from .ingest import MAX_VIDEO_BYTES, download_video, fetch_remote_captions, remote_duration_sec
from .transcribe import transcribe_video

logger = logging.getLogger(__name__)

MIN_TEXT_LEN = 50
MAX_DURATION_SEC = 180
ALLOWED_EXTENSIONS = {'.mp4', '.webm', '.mov', '.m4v'}
ALLOWED_CONTENT_TYPES = {
    'video/mp4',
    'video/webm',
    'video/quicktime',
    'video/x-m4v',
}
_GENERIC_CONTENT_TYPES = {'', 'application/octet-stream', 'binary/octet-stream'}


@dataclass
class VideoExtraction:
    kind: str
    source: str
    text: str = ''
    frames: list[bytes] = field(default_factory=list)


def require_ffmpeg() -> None:
    if shutil.which('ffmpeg') is None or shutil.which('ffprobe') is None:
        raise VideoExtractError('ffmpeg is not installed. Install ffmpeg and try again.')


def _normalize_url(url: str) -> str:
    value = (url or '').strip()
    if not value.lower().startswith(('http://', 'https://')):
        value = 'https://' + value.lstrip('/')
    return value


def _content_type(uploaded) -> str:
    raw = getattr(uploaded, 'content_type', '') or ''
    return raw.split(';', 1)[0].strip().lower()


def extract_from_upload(uploaded) -> VideoExtraction:
    name = Path(getattr(uploaded, 'name', '') or 'upload.mp4').name
    suffix = Path(name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise VideoExtractError('Upload an MP4, WEBM, or MOV video.')
    content_type = _content_type(uploaded)
    if content_type not in _GENERIC_CONTENT_TYPES and content_type not in ALLOWED_CONTENT_TYPES:
        raise VideoExtractError('Upload an MP4, WEBM, or MOV video.')
    size = int(getattr(uploaded, 'size', 0) or 0)
    if size <= 0:
        raise VideoExtractError('The video file is empty.')
    if size > MAX_VIDEO_BYTES:
        raise VideoExtractError('Video is too large. Maximum size is 80 MB.')

    with tempfile.TemporaryDirectory() as directory:
        dest = Path(directory) / f'upload{suffix}'
        with dest.open('wb') as handle:
            for chunk in uploaded.chunks():
                handle.write(chunk)
        return extract_media_file(dest)


def _with_frames(source: str, text: str, path: Path) -> VideoExtraction:
    """Pair usable text with frames when ffmpeg can read the file."""
    frames = sample_frames(path)
    if frames:
        return VideoExtraction(kind='both', source=f'{source}+frames', text=text, frames=frames)
    return VideoExtraction(kind='text', source=source, text=text)


def extract_from_url(url: str) -> VideoExtraction:
    normalized = _normalize_url(url)
    ok, error = assert_public_http_url(normalized)
    if not ok:
        raise VideoExtractError(error or 'This URL is not allowed.')

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        subs_dir = root / 'subs'
        raw = fetch_remote_captions(normalized, subs_dir)
        text = captions_to_text(raw)
        if len(text) >= MIN_TEXT_LEN:
            duration = remote_duration_sec(normalized)
            if duration is not None and duration > MAX_DURATION_SEC:
                return VideoExtraction(kind='text', source='captions', text=text)
            try:
                require_ffmpeg()
                video_path = download_video(normalized, root / 'download')
            except VideoExtractError:
                return VideoExtraction(kind='text', source='captions', text=text)
            return _with_frames('captions', text, video_path)
        require_ffmpeg()
        video_path = download_video(normalized, root / 'download')
        return extract_media_file(video_path, prior_text=text)


def extract_media_file(path: Path, prior_text: str = '') -> VideoExtraction:
    """Read captions, then transcribe, and sample frames whenever text exists."""
    require_ffmpeg()
    embedded = captions_to_text(read_embedded_captions(path))
    best = embedded if len(embedded) >= len(prior_text or '') else (prior_text or '')
    if len(best) >= MIN_TEXT_LEN:
        return _with_frames('captions', best, path)

    duration = probe_duration(path)
    if duration is None:
        raise VideoExtractError('Could not read the video.')
    if duration > MAX_DURATION_SEC:
        raise VideoExtractError('This video is longer than 3 minutes.')

    try:
        transcript = (transcribe_video(path) or '').strip()
    except Exception:
        logger.exception('Local transcription failed; continuing with sampled frames')
        transcript = ''
    if len(transcript) >= MIN_TEXT_LEN:
        return _with_frames('transcript', transcript, path)

    frames = sample_frames(path)
    if not frames:
        raise VideoExtractError('This video has no captions, speech, or frames to analyze.')
    return VideoExtraction(kind='frames', source='frames', frames=frames)
