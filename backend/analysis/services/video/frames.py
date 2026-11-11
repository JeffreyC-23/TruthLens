"""Sample a few JPEG frames from a video with ffmpeg."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

FRAME_COUNT = 4


def probe_duration(path: Path) -> float | None:
    if shutil.which('ffprobe') is None:
        return None
    try:
        proc = subprocess.run(
            [
                'ffprobe', '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    try:
        duration = float((proc.stdout or '').strip())
    except ValueError:
        return None
    if duration <= 0:
        return None
    return duration


def sample_frames(path: Path, count: int = FRAME_COUNT) -> list[bytes]:
    """
    Grab `count` JPEGs at even timestamps, skipping the first and last instant.

    A 4-frame sample uses 20%, 40%, 60%, and 80% of the duration.
    """
    if shutil.which('ffmpeg') is None:
        return []
    duration = probe_duration(path)
    if duration is None:
        return []
    stamps = [duration * (index + 1) / (count + 1) for index in range(count)]
    frames: list[bytes] = []
    with tempfile.TemporaryDirectory() as directory:
        dest = Path(directory)
        for index, stamp in enumerate(stamps):
            out = dest / f'frame_{index}.jpg'
            try:
                proc = subprocess.run(
                    [
                        'ffmpeg', '-y',
                        '-ss', f'{stamp:.3f}',
                        '-i', str(path),
                        '-frames:v', '1',
                        '-vf', 'scale=w=min(768\\,iw):h=-2',
                        '-q:v', '5',
                        str(out),
                    ],
                    capture_output=True,
                    timeout=30,
                )
            except (OSError, subprocess.TimeoutExpired):
                continue
            if proc.returncode == 0 and out.is_file() and out.stat().st_size > 0:
                frames.append(out.read_bytes())
    return frames
