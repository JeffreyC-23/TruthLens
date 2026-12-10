import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase

from analysis.services.video.captions import captions_to_text
from analysis.services.video.errors import VideoExtractError
from analysis.services.video.extract import extract_from_url, extract_media_file
from analysis.services.video.transcribe import _ignore_unsupported_av_options

ROLLING_VTT = """WEBVTT

00:00:01.000 --> 00:00:02.000
hello world

00:00:01.500 --> 00:00:02.500
hello world this is a caption

00:00:02.000 --> 00:00:03.500 align:start position:0%
hello world <c>this is a caption</c> about the city council vote today

1
00:00:04,000 --> 00:00:05,000
hello world this is a caption about the city council vote today
"""


class AvCompatTests(SimpleTestCase):
    def test_drops_metadata_errors_when_pyav_rejects_it(self):
        import av

        original = av.open

        def strict_open(*args, **kwargs):
            if 'metadata_errors' in kwargs:
                raise TypeError("open() got an unexpected keyword argument 'metadata_errors'")
            return kwargs

        av.open = strict_open
        try:
            _ignore_unsupported_av_options()
            opened = av.open('clip.mp4', mode='r', metadata_errors='ignore')
        finally:
            av.open = original
        self.assertEqual(opened, {'mode': 'r'})


class CaptionCleanupTests(SimpleTestCase):
    def test_drops_timestamps_tags_and_rolling_lines(self):
        text = captions_to_text(ROLLING_VTT)
        self.assertNotIn('-->', text)
        self.assertNotIn('00:00', text)
        self.assertNotIn('<c>', text)
        self.assertEqual(text.count('hello world'), 1)
        self.assertIn('city council vote today', text)


_EMPTY_INFO = {'title': '', 'channel': '', 'description': ''}


class VideoExtractRoutingTests(SimpleTestCase):
    @patch('analysis.services.video.extract.fetch_remote_info', return_value=_EMPTY_INFO)
    @patch('analysis.services.video.extract.download_video')
    @patch('analysis.services.video.extract.transcribe_video')
    @patch('analysis.services.video.extract.remote_duration_sec', return_value=240)
    @patch('analysis.services.video.extract.fetch_remote_captions', return_value=ROLLING_VTT)
    @patch('analysis.services.video.extract.assert_public_http_url', return_value=(True, ''))
    def test_long_captions_skip_whisper_and_download(self, _public, _captions, _duration, whisper, download, _info):
        result = extract_from_url('https://example.com/watch?v=1')
        self.assertEqual(result.kind, 'text')
        self.assertEqual(result.source, 'captions')
        self.assertGreaterEqual(len(result.text), 50)
        whisper.assert_not_called()
        download.assert_not_called()

    @patch('analysis.services.video.extract.fetch_remote_info', return_value=_EMPTY_INFO)
    @patch('analysis.services.video.extract.sample_frames', return_value=[b'frame-a'])
    @patch('analysis.services.video.extract.download_video', return_value=Path('/tmp/clip.mp4'))
    @patch('analysis.services.video.extract.transcribe_video')
    @patch('analysis.services.video.extract.remote_duration_sec', return_value=60)
    @patch('analysis.services.video.extract.fetch_remote_captions', return_value=ROLLING_VTT)
    @patch('analysis.services.video.extract.assert_public_http_url', return_value=(True, ''))
    @patch('analysis.services.video.extract.require_ffmpeg')
    def test_short_captions_include_frames(
        self, _ffmpeg, _public, _captions, _duration, whisper, _download, _frames, _info,
    ):
        result = extract_from_url('https://example.com/watch?v=1')
        self.assertEqual(result.kind, 'both')
        self.assertEqual(result.source, 'captions+frames')
        self.assertEqual(result.frames, [b'frame-a'])
        whisper.assert_not_called()

    @patch('analysis.services.video.extract.fetch_remote_info', return_value=_EMPTY_INFO)
    @patch('analysis.services.video.extract.download_video', side_effect=VideoExtractError('download failed'))
    @patch('analysis.services.video.extract.transcribe_video')
    @patch('analysis.services.video.extract.remote_duration_sec', return_value=60)
    @patch('analysis.services.video.extract.fetch_remote_captions', return_value=ROLLING_VTT)
    @patch('analysis.services.video.extract.assert_public_http_url', return_value=(True, ''))
    @patch('analysis.services.video.extract.require_ffmpeg')
    def test_caption_download_failure_stays_text_only(
        self, _ffmpeg, _public, _captions, _duration, whisper, _download, _info,
    ):
        result = extract_from_url('https://example.com/watch?v=1')
        self.assertEqual(result.kind, 'text')
        self.assertEqual(result.source, 'captions')
        whisper.assert_not_called()

    @patch('analysis.services.video.extract.sample_frames', return_value=[b'frame-a', b'frame-b'])
    @patch('analysis.services.video.extract.transcribe_video')
    @patch('analysis.services.video.extract.read_embedded_captions', return_value=ROLLING_VTT)
    @patch('analysis.services.video.extract.require_ffmpeg')
    def test_file_captions_include_frames(self, _ffmpeg, _embedded, whisper, _frames):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'clip.mp4'
            path.write_bytes(b'0000')
            result = extract_media_file(path)
        self.assertEqual(result.kind, 'both')
        self.assertEqual(result.source, 'captions+frames')
        self.assertEqual(result.frames, [b'frame-a', b'frame-b'])
        whisper.assert_not_called()

    @patch('analysis.services.video.extract.sample_frames', return_value=[b'frame-a'])
    @patch(
        'analysis.services.video.extract.transcribe_video',
        side_effect=TypeError("open() got an unexpected keyword argument 'metadata_errors'"),
    )
    @patch('analysis.services.video.extract.probe_duration', return_value=20.0)
    @patch('analysis.services.video.extract.read_embedded_captions', return_value='')
    @patch('analysis.services.video.extract.require_ffmpeg')
    def test_transcription_crash_uses_frames(self, _ffmpeg, _embedded, _probe, _whisper, _frames):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'clip.mp4'
            path.write_bytes(b'0000')
            result = extract_media_file(path)
        self.assertEqual(result.kind, 'frames')
        self.assertEqual(result.frames, [b'frame-a'])

    @patch('analysis.services.video.extract.sample_frames', return_value=[b'frame-a', b'frame-b'])
    @patch('analysis.services.video.extract.transcribe_video', return_value='hi')
    @patch('analysis.services.video.extract.probe_duration', return_value=20.0)
    @patch('analysis.services.video.extract.read_embedded_captions', return_value='')
    @patch('analysis.services.video.extract.require_ffmpeg')
    def test_empty_transcript_uses_frames(self, _ffmpeg, _embedded, _probe, whisper, frames):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'clip.mp4'
            path.write_bytes(b'0000')
            result = extract_media_file(path)
        self.assertEqual(result.kind, 'frames')
        self.assertEqual(result.source, 'frames')
        self.assertEqual(result.frames, [b'frame-a', b'frame-b'])
        whisper.assert_called_once()
        frames.assert_called_once()

    @patch('analysis.services.video.extract.transcribe_video')
    @patch('analysis.services.video.extract.probe_duration', return_value=181.0)
    @patch('analysis.services.video.extract.read_embedded_captions', return_value='')
    @patch('analysis.services.video.extract.require_ffmpeg')
    def test_long_video_is_rejected_before_whisper(self, _ffmpeg, _embedded, _probe, whisper):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'clip.mp4'
            path.write_bytes(b'0000')
            with self.assertRaises(VideoExtractError) as caught:
                extract_media_file(path)
        self.assertIn('3 minutes', str(caught.exception))
        whisper.assert_not_called()

    @patch('analysis.services.video.extract.fetch_remote_info', return_value={
        'title': 'Jensen Huang notes',
        'channel': 'CNN',
        'description': 'A Reuters photo of the hearing.',
    })
    @patch('analysis.services.video.extract.download_video')
    @patch('analysis.services.video.extract.transcribe_video')
    @patch('analysis.services.video.extract.remote_duration_sec', return_value=240)
    @patch('analysis.services.video.extract.fetch_remote_captions', return_value=ROLLING_VTT)
    @patch('analysis.services.video.extract.assert_public_http_url', return_value=(True, ''))
    def test_url_keeps_title_channel_and_page(self, _public, _captions, _duration, whisper, download, _info):
        result = extract_from_url('example.com/watch?v=1')
        self.assertEqual(result.title, 'Jensen Huang notes')
        self.assertEqual(result.channel, 'CNN')
        self.assertEqual(result.description, 'A Reuters photo of the hearing.')
        self.assertEqual(result.page_url, 'https://example.com/watch?v=1')
        whisper.assert_not_called()
        download.assert_not_called()

    @patch('analysis.services.video.extract.fetch_remote_info', return_value={
        'title': 'Jensen Huang notes',
        'channel': 'CNN',
        'description': '',
    })
    @patch('analysis.services.video.extract.sample_frames', return_value=[b'frame-a'])
    @patch('analysis.services.video.extract.download_video')
    @patch(
        'analysis.services.video.extract.transcribe_video',
        return_value='Jensen Huang told the Senate the notes were his talking points today.',
    )
    @patch('analysis.services.video.extract.probe_duration', return_value=20.0)
    @patch('analysis.services.video.extract.read_embedded_captions', return_value='')
    @patch('analysis.services.video.extract.remote_duration_sec', return_value=None)
    @patch('analysis.services.video.extract.fetch_remote_captions', return_value='')
    @patch('analysis.services.video.extract.assert_public_http_url', return_value=(True, ''))
    @patch('analysis.services.video.extract.require_ffmpeg')
    def test_transcription_receives_the_title(
        self, _ffmpeg, _public, _captions, _duration, _embedded, _probe, whisper, download, _frames, _info,
    ):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'clip.mp4'
            path.write_bytes(b'0000')
            download.return_value = path
            result = extract_from_url('https://example.com/watch?v=1')
        self.assertEqual(result.kind, 'both')
        self.assertEqual(result.title, 'Jensen Huang notes')
        whisper.assert_called_once()
        self.assertEqual(whisper.call_args.kwargs.get('initial_prompt'), 'Jensen Huang notes')
