from unittest.mock import patch
from uuid import uuid4

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from analysis.authentication import SupabaseUser
from analysis.services.guest_token import mint_guest_token


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'])
class AnalyzeApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        token, _, _ = mint_guest_token()
        self.guest_headers = {'HTTP_X_GUEST_TOKEN': token}

    def test_analyze_rejects_short_text(self):
        response = self.client.post(
            '/api/analyze/',
            {'text': 'too short'},
            format='json',
            **self.guest_headers,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('text', response.data)

    @patch('analysis.views.run_analysis')
    def test_analyze_returns_mocked_result(self, mock_run_analysis):
        mock_run_analysis.return_value = {
            'individual': [],
            'consensus': {
                'label': 'Reliable',
                'stress_score': 12,
                'confidence': 80,
                'explanation': 'mocked',
                'suspicious_claims': [],
                'risky_phrases': [],
                'recommendation': 'None needed.',
            },
            'usage': {
                'provider_breakdown': {},
                'tokens_input': 0,
                'tokens_output': 0,
                'estimated_cost_usd': '0',
                'agents_invoked': 0,
            },
        }
        payload = {'text': 'A' * 50}
        response = self.client.post('/api/analyze/', payload, format='json', **self.guest_headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['consensus']['label'], 'Reliable')
        mock_run_analysis.assert_called_once_with('A' * 50, commercial=True)


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'])
class ConversationApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_conversations_require_authorization(self):
        response = self.client.get('/api/conversations/')
        self.assertEqual(response.status_code, 401)

    def test_preview_paths_round_trip(self):
        user = SupabaseUser(str(uuid4()), 'member@example.com', {'app_metadata': {}})
        self.client.force_authenticate(user=user)
        response = self.client.post(
            '/api/conversations/',
            {
                'input_type': 'video',
                'content': 'The hearing notes were read aloud.',
                'image_path': 'local/frameone.jpg',
                'preview_paths': ['local/frameone.jpg', 'local/frametwo.jpg'],
                'consensus': {'label': 'Reliable', 'stress_score': 10},
                'individual': [],
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        saved = next(row for row in response.data['messages'] if row['role'] == 'user')
        self.assertEqual(saved['preview_paths'], ['local/frameone.jpg', 'local/frametwo.jpg'])
        self.assertEqual(saved['image_path'], 'local/frameone.jpg')

    def test_preview_paths_reject_a_parent_path(self):
        user = SupabaseUser(str(uuid4()), 'member@example.com', {'app_metadata': {}})
        self.client.force_authenticate(user=user)
        response = self.client.post(
            '/api/conversations/',
            {
                'input_type': 'image',
                'content': 'photo.png',
                'preview_paths': ['../secret.png'],
                'consensus': {'label': 'Reliable'},
                'individual': [],
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
