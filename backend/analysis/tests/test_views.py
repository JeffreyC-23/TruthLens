import json
from unittest.mock import patch

from django.test import TestCase

from analysis.services.guest_token import mint_guest_token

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
        mock_run.assert_called_once_with(VALID_TEXT)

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

    @patch('analysis.views.fetch_page_text', return_value=(None, 'Could not fetch page'))
    def test_fetch_error_returns_400(self, _mock):
        resp = self.client.post(
            self.url,
            data=json.dumps({'url': 'https://example.com'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('error', resp.json())
