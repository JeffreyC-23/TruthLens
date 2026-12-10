import json
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from analysis.services.capabilities import VISION_UNAVAILABLE_MESSAGE, vision_available
from analysis.services.guest_token import mint_guest_token

_NO_KEYS = {
    'OPENAI_API_KEY': '',
    'GEMINI_API_KEY': '',
    'ANTHROPIC_API_KEY': '',
}
_ONE_KEY = {
    'OPENAI_API_KEY': 'test-openai-key',
    'GEMINI_API_KEY': '',
    'ANTHROPIC_API_KEY': '',
}


def _guest_auth():
    token, _, _ = mint_guest_token()
    return {'HTTP_X_GUEST_TOKEN': token}


class VisionFlagTests(TestCase):
    def test_no_commercial_keys_means_no_vision(self):
        with override_settings(**_NO_KEYS):
            self.assertFalse(vision_available())

    def test_one_commercial_key_enables_vision(self):
        with override_settings(**_ONE_KEY):
            self.assertTrue(vision_available())

    def test_quota_reports_only_the_boolean(self):
        with override_settings(**_NO_KEYS):
            response = self.client.get('/api/guest/quota/', **_guest_auth())
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()['vision'], False)
        body = json.dumps(response.json())
        self.assertNotIn('OPENAI', body)
        self.assertNotIn('api_key', body.lower())

    def test_quota_vision_true_with_one_key(self):
        with override_settings(**_ONE_KEY):
            response = self.client.get('/api/guest/quota/', **_guest_auth())
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()['vision'], True)
        self.assertNotIn('test-openai-key', json.dumps(response.json()))


_ALLOW_THROTTLE = patch(
    'analysis.throttles.AnalysisAnonRateThrottle.allow_request',
    return_value=True,
)


@override_settings(**_NO_KEYS)
class VisionRequiredApiTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _ALLOW_THROTTLE.start()

    @classmethod
    def tearDownClass(cls):
        _ALLOW_THROTTLE.stop()
        super().tearDownClass()

    @patch('analysis.views.run_analysis_image')
    def test_photo_is_rejected_before_analysis(self, mock_run):
        upload = SimpleUploadedFile('shot.png', b'png-bytes', content_type='image/png')
        response = self.client.post(
            '/api/analyze-image/',
            {'image': upload},
            **_guest_auth(),
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error'], VISION_UNAVAILABLE_MESSAGE)
        mock_run.assert_not_called()

    @patch('analysis.views.extract_from_url')
    @patch('analysis.views.run_analysis')
    def test_video_is_rejected_before_reading_the_file(self, mock_run, mock_extract):
        response = self.client.post(
            '/api/analyze-video/',
            {'url': 'https://example.com/watch?v=1'},
            **_guest_auth(),
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error'], VISION_UNAVAILABLE_MESSAGE)
        mock_run.assert_not_called()
        mock_extract.assert_not_called()


@override_settings(**_ONE_KEY)
class VisionConfiguredApiTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _ALLOW_THROTTLE.start()

    @classmethod
    def tearDownClass(cls):
        _ALLOW_THROTTLE.stop()
        super().tearDownClass()

    def test_photo_without_a_file_is_not_blocked_as_free_check(self):
        response = self.client.post('/api/analyze-image/', {}, **_guest_auth())
        self.assertEqual(response.status_code, 400)
        self.assertNotEqual(response.json()['error'], VISION_UNAVAILABLE_MESSAGE)
        self.assertIn('No image provided', response.json()['error'])

    def test_video_without_a_file_is_not_blocked_as_free_check(self):
        response = self.client.post('/api/analyze-video/', {}, **_guest_auth())
        self.assertEqual(response.status_code, 400)
        self.assertNotEqual(response.json()['error'], VISION_UNAVAILABLE_MESSAGE)
        self.assertIn('video', response.json()['error'].lower())
