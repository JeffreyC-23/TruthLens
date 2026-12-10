"""Local speech-to-text. The Whisper model stays in memory for later requests."""

from __future__ import annotations

import os
import re
from pathlib import Path

_model = None
_model_name = None
_SPACE_RE = re.compile(r'\s+')


def get_model():
    """Load faster-whisper once per process, and again only if the model name changes."""
    global _model, _model_name
    name = (os.environ.get('WHISPER_MODEL') or 'base').strip() or 'base'
    if _model is not None and _model_name == name:
        return _model
    from faster_whisper import WhisperModel

    _model = WhisperModel(name, device='cpu', compute_type='int8')
    _model_name = name
    return _model


def _collect(segments) -> list[str]:
    parts = []
    for segment in segments:
        text = (getattr(segment, 'text', '') or '').strip()
        if text:
            parts.append(text)
    return parts


def _ignore_unsupported_av_options() -> None:
    """faster-whisper 1.2 passes metadata_errors to av.open. PyAV 19's builtin does not accept it.

    The installed open() is a Cython builtin, so its signature cannot be inspected.
    Retry without the keyword only when PyAV rejects that argument.
    """
    import av

    current = av.open
    if getattr(current, '_truthlens_compat', False):
        return

    def open_compat(*args, **kwargs):
        try:
            return current(*args, **kwargs)
        except TypeError as exc:
            if 'metadata_errors' not in kwargs or 'metadata_errors' not in str(exc):
                raise
            kwargs.pop('metadata_errors', None)
            return current(*args, **kwargs)

    open_compat._truthlens_compat = True
    av.open = open_compat


def transcribe_video(path: Path, initial_prompt: str = '') -> str:
    """Transcribe speech. A title in initial_prompt keeps proper names intact."""
    _ignore_unsupported_av_options()
    model = get_model()
    prompt = _SPACE_RE.sub(' ', (initial_prompt or '').strip())
    kwargs = {'initial_prompt': prompt[:400]} if prompt else {}
    try:
        segments, _info = model.transcribe(str(path), vad_filter=True, **kwargs)
        parts = _collect(segments)
    except RuntimeError as exc:
        # Python 3.14 has no onnxruntime build. VAD is optional; transcription still runs.
        if 'onnxruntime' not in str(exc).lower():
            raise
        segments, _info = model.transcribe(str(path), vad_filter=False, **kwargs)
        parts = _collect(segments)
    return _SPACE_RE.sub(' ', ' '.join(parts)).strip()
