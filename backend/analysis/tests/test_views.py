import json
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from analysis.services.guest_token import mint_guest_token
from analysis.services.video.extract import VideoExtraction

MOCK_VERDICT = {
    'individual': [{'agent': 'gpt', 'label': 'Reliable', 'stress_score': 20, 'confidence': 90,
                    'explanation': 'ok', 'suspicious_claims': [], 'risky_phrases': [],
                    'recommendation': 'none'}],
    'consensus': {'label': 'Reliable', 'stress_score': 20, 'confidence': 90,
                  'explanation': 'ok', 'suspicious_claims': [], 'risky_phrases': [],
                  'recommendation': 'none'},
}

VALID_TEXT = 'a' * 50


def _guest_auth():
    token, _, _ = mint_guest_token()
    return {'HTTP_X_GUEST_TOKEN': token}

# Patch the throttle for all view tests so the cache state from previous test runs
# doesn't cause spurious 429s during CI.
_throttle_patch = patch(
    'analysis.throttles.AnalysisAnonRateThrottle.allow_request',
    return_value=True,
)


class AnalyzeViewTest(TestCase):
    url = '/api/analyze/'

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _throttle_patch.start()

    @classmethod
    def tearDownClass(cls):
        _throttle_patch.stop()
        super().tearDownClass()

    @patch('analysis.views.run_analysis', return_value=MOCK_VERDICT)
    def test_valid_text_returns_200(self, mock_run):
        resp = self.client.post(
            self.url,
            data=json.dumps({'text': VALID_TEXT}),
            content_type='application/json',
            **_guest_auth(),
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIn('consensus', body)
        self.assertIn('individual', body)
        mock_run.assert_called_once_with(VALID_TEXT, commercial=True)

    def test_short_text_returns_400(self):
        resp = self.client.post(
            self.url,
            data=json.dumps({'text': 'short'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)

    @patch('analysis.views.run_analysis', side_effect=RuntimeError('agents down'))
    def test_agent_failure_returns_500(self, _mock):
        resp = self.client.post(
            self.url,
            data=json.dumps({'text': VALID_TEXT}),
            content_type='application/json',
            **_guest_auth(),
        )
        self.assertEqual(resp.status_code, 500)
        self.assertIn('error', resp.json())
        self.assertNotIn('agents down', resp.json()['error'])


class AnalyzeUrlViewTest(TestCase):
    url = '/api/analyze-url/'

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _throttle_patch.start()

    @classmethod
    def tearDownClass(cls):
        _throttle_patch.stop()
        super().tearDownClass()

    @patch('analysis.views.fetch_page_text', return_value=('a' * 200, None))
    @patch('analysis.views.run_analysis', return_value=MOCK_VERDICT)
    def test_valid_url_returns_200(self, mock_run, _mock_fetch):
        resp = self.client.post(
            self.url,
            data=json.dumps({'url': 'https://example.com/article'}),
            content_type='application/json',
            **_guest_auth(),
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('consensus', resp.json())
        self.assertNotIn('page_title', resp.json())

    @patch(
        'analysis.views.fetch_page_text',
        return_value=('a' * 200, None, 'Senate passes climate bill'),
    )
    @patch('analysis.views.run_analysis', return_value=MOCK_VERDICT)
    def test_url_response_includes_page_title(self, _mock_run, _mock_fetch):
        resp = self.client.post(
            self.url,
            data=json.dumps({'url': 'https://example.com/article'}),
            content_type='application/json',
            **_guest_auth(),
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['page_title'], 'Senate passes climate bill')

    @patch('analysis.views.fetch_page_text', return_value=(None, 'Could not fetch page'))
    def test_fetch_error_returns_400(self, _mock):
        resp = self.client.post(
            self.url,
            data=json.dumps({'url': 'https://example.com'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('error', resp.json())


class AnalyzeVideoViewTest(TestCase):
    url = '/api/analyze-video/'

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _throttle_patch.start()

    @classmethod
    def tearDownClass(cls):
        _throttle_patch.stop()
        super().tearDownClass()

    @patch('analysis.views.run_analysis_video_text', return_value=MOCK_VERDICT)
    @patch('analysis.views.extract_from_url')
    def test_text_routes_to_run_analysis(self, mock_extract, mock_run):
        transcript = 'The council voted on the budget after the hearing. ' * 2
        mock_extract.return_value = VideoExtraction(kind='text', source='captions', text=transcript)
        resp = self.client.post(
            self.url,
            {'url': 'https://example.com/watch?v=1'},
            **_guest_auth(),
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body['video_source'], 'captions')
        self.assertEqual(body['video_text'], transcript)
        self.assertIn('consensus', body)
        called = mock_run.call_args[0][0]
        self.assertTrue(called.startswith('Transcript of a user-submitted video:'))
        self.assertIn(transcript, called)

    @patch('analysis.views.run_analysis_frames', return_value=MOCK_VERDICT)
    @patch('analysis.views.extract_from_upload')
    def test_frames_route_to_run_analysis_frames(self, mock_extract, mock_frames):
        frame = b'\xff\xd8fake-jpeg'
        mock_extract.return_value = VideoExtraction(kind='frames', source='frames', frames=[frame])
        upload = SimpleUploadedFile('clip.mp4', b'not-a-real-video', content_type='video/mp4')
        resp = self.client.post(self.url, {'video': upload}, **_guest_auth())
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body['video_source'], 'frames')
        self.assertIn('preview_frame', body)
        images = mock_frames.call_args[0][0]
        self.assertEqual(len(images), 1)
        self.assertEqual(images[0][1], 'image/jpeg')
        self.assertEqual(len(body['preview_frames']), 1)

    @patch('analysis.views.run_analysis_video', return_value=MOCK_VERDICT)
    @patch('analysis.views.extract_from_url')
    def test_both_routes_to_run_analysis_video(self, mock_extract, mock_run):
        transcript = 'The council voted on the budget after the hearing. ' * 2
        mock_extract.return_value = VideoExtraction(
            kind='both',
            source='captions+frames',
            text=transcript,
            frames=[b'\xff\xd8one', b'\xff\xd8two'],
        )
        resp = self.client.post(
            self.url,
            {'url': 'https://example.com/watch?v=1'},
            **_guest_auth(),
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body['video_source'], 'captions+frames')
        self.assertEqual(body['video_text'], transcript)
        self.assertEqual(len(body['preview_frames']), 2)
        mock_run.assert_called_once()
        called_text, called_images = mock_run.call_args[0]
        self.assertTrue(called_text.startswith('Transcript of a user-submitted video:'))
        self.assertIn(transcript, called_text)
        self.assertEqual(len(called_images), 2)

    @patch('analysis.views.run_analysis_video', return_value=MOCK_VERDICT)
    @patch('analysis.views.extract_from_url')
    def test_named_publisher_leads_the_transcript(self, mock_extract, mock_run):
        transcript = 'The council voted on the budget after the hearing. ' * 2
        mock_extract.return_value = VideoExtraction(
            kind='both',
            source='captions+frames',
            text=transcript,
            frames=[b'\xff\xd8one'],
            title='Jensen Huang notes',
            channel='CNN',
            page_url='https://www.youtube.com/shorts/example',
            description='A Reuters photo.',
        )
        resp = self.client.post(
            self.url,
            {'url': 'https://www.youtube.com/shorts/example'},
            **_guest_auth(),
        )
        self.assertEqual(resp.status_code, 200)
        called_text = mock_run.call_args[0][0]
        self.assertIn('Publisher: CNN', called_text)
        self.assertIn('Title: Jensen Huang notes', called_text)
        self.assertIn('URL: https://www.youtube.com/shorts/example', called_text)
        self.assertIn(transcript, called_text)
        self.assertLess(called_text.index('Publisher: CNN'), called_text.index('Transcript:'))

    @patch('analysis.views.MAX_VIDEO_BYTES', 4)
    def test_oversized_upload_returns_400(self):
        upload = SimpleUploadedFile('clip.mp4', b'12345', content_type='video/mp4')
        resp = self.client.post(self.url, {'video': upload})
        self.assertEqual(resp.status_code, 400)
        self.assertIn('80 MB', resp.json()['error'])

    @patch('analysis.views.run_analysis')
    def test_private_url_returns_400(self, mock_run):
        resp = self.client.post(
            self.url,
            {'url': 'http://127.0.0.1/v.mp4'},
            **_guest_auth(),
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('not allowed', resp.json()['error'].lower())
        mock_run.assert_not_called()
