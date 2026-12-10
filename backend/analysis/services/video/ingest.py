"""Download a public video, or its captions, with yt-dlp."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from .errors import VideoExtractError

MAX_VIDEO_BYTES = 80 * 1024 * 1024
_VIDEO_SUFFIXES = {'.mp4', '.webm', '.mkv', '.mov', '.m4v'}


def _yt_dlp_cmd(args: list[str]) -> list[str]:
    cmd = [sys.executable, '-m', 'yt_dlp', '--no-colors', '--no-playlist']
    # YouTube challenge solving needs a JS runtime. Node is enough when present.
    if shutil.which('node'):
        cmd.extend(['--js-runtimes', 'node'])
    cmd.extend(args)
    return cmd


def _run_yt_dlp(args: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            _yt_dlp_cmd(args),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise VideoExtractError('The video took too long to read.') from exc
    except OSError as exc:
        raise VideoExtractError('yt-dlp is not installed.') from exc


def _best_subtitle_raw(dest: Path) -> str:
    files = [path for path in dest.glob('*') if path.suffix.lower() in {'.vtt', '.srt'} and path.is_file()]
    if not files:
        return ''

    def rank(path: Path) -> tuple[int, int]:
        name = path.name.lower()
        english = 0 if '.en.' in name or name.endswith('.en.vtt') or name.endswith('.en.srt') else 1
        return (english, -path.stat().st_size)

    files.sort(key=rank)
    return files[0].read_text(encoding='utf-8', errors='replace')


def _clean_meta(value: str, limit: int) -> str:
    text = ' '.join((value or '').split())
    if not text or text.upper() == 'NA':
        return ''
    return text[:limit]


def _parse_remote_info(stdout: str) -> dict:
    """yt-dlp prints title, channel, uploader, then the description."""
    lines = (stdout or '').splitlines()
    title = _clean_meta(lines[0] if lines else '', 300)
    channel = _clean_meta(lines[1] if len(lines) > 1 else '', 200)
    uploader = _clean_meta(lines[2] if len(lines) > 2 else '', 200)
    description = _clean_meta(' '.join(lines[3:]), 500)
    return {
        'title': title,
        'channel': channel or uploader,
        'description': description,
    }


def fetch_remote_info(url: str) -> dict:
    """Title, channel, and a short description. A failure returns empty strings."""
    empty = {'title': '', 'channel': '', 'description': ''}
    try:
        proc = _run_yt_dlp(
            [
                '--skip-download',
                '--print', '%(title)s',
                '--print', '%(channel)s',
                '--print', '%(uploader)s',
                '--print', '%(description).500s',
                url,
            ],
            timeout=45,
        )
    except VideoExtractError:
        return empty
    if proc.returncode != 0:
        return empty
    return _parse_remote_info(proc.stdout or '')


def remote_duration_sec(url: str) -> float | None:
    """Best-effort duration in seconds. Missing metadata returns None."""
    try:
        proc = _run_yt_dlp(
            ['--skip-download', '--print', 'duration', url],
            timeout=45,
        )
    except VideoExtractError:
        return None
    if proc.returncode != 0:
        return None
    lines = [line.strip() for line in (proc.stdout or '').splitlines() if line.strip()]
    if not lines:
        return None
    try:
        duration = float(lines[-1])
    except ValueError:
        return None
    if duration <= 0:
        return None
    return duration


def fetch_remote_captions(url: str, dest: Path) -> str:
    """Download subtitles only. Missing captions return an empty string."""
    dest.mkdir(parents=True, exist_ok=True)
    proc = _run_yt_dlp(
        [
            '--skip-download',
            '--write-subs',
            '--write-auto-subs',
            '--sub-langs', 'en.*,en',
            '--sub-format', 'vtt/srt/best',
            '-o', str(dest / 'subs.%(ext)s'),
            url,
        ],
        timeout=90,
    )
    if proc.returncode != 0:
        return ''
    return _best_subtitle_raw(dest)


def download_video(url: str, dest: Path) -> Path:
    """Download one video file, capped at 80 MB."""
    dest.mkdir(parents=True, exist_ok=True)
    proc = _run_yt_dlp(
        [
            '--max-filesize', '80M',
            '-f', 'bv*+ba/b',
            '--merge-output-format', 'mp4',
            '-o', str(dest / 'media.%(ext)s'),
            url,
        ],
        timeout=150,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or '').strip().splitlines()
        tail = detail[-1][:240] if detail else 'download failed'
        raise VideoExtractError(f'Could not read that video. {tail}')

    files = [
        path for path in dest.iterdir()
        if path.is_file()
        and path.suffix.lower() in _VIDEO_SUFFIXES
        and not path.name.endswith('.part')
    ]
    if not files:
        raise VideoExtractError('Could not read that video.')
    chosen = max(files, key=lambda path: path.stat().st_size)
    if chosen.stat().st_size > MAX_VIDEO_BYTES:
        raise VideoExtractError('Video is too large. Maximum size is 80 MB.')
    if chosen.stat().st_size <= 0:
        raise VideoExtractError('Could not read that video.')
    return chosen
