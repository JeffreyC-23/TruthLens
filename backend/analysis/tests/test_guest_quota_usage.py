# analysis/tests/test_guest_quota_usage.py — Guest tokens, quotas, usage, admin.

from unittest.mock import patch
from uuid import uuid4

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from analysis.authentication import SupabaseUser
from analysis.models import UsageEvent
from analysis.services.guest_token import mint_guest_token


MOCK_RESULT = {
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
        'provider_breakdown': {'gpt': {'input_tokens': 100, 'output_tokens': 50, 'model': 'gpt-4o'}},
        'tokens_input': 100,
        'tokens_output': 50,
        'estimated_cost_usd': '0.000750',
        'agents_invoked': 1,
    },
}


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
    GUEST_DAILY_ANALYZE_LIMIT=2,
    USER_DAILY_ANALYZE_LIMIT=50,
    IP_DAILY_ANALYZE_LIMIT=100,
    ADMIN_EMAILS=['admin@example.com'],
    ADMIN_USER_IDS=[],
    THROTTLE_AI_RATE='1000/minute',
    THROTTLE_ANON_RATE='1000/minute',
    OPENAI_API_KEY='test-openai-key',
    GEMINI_API_KEY='',
    ANTHROPIC_API_KEY='',
)
class GuestQuotaUsageTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def _guest_headers(self):
        token, guest_id, _ = mint_guest_token()
        return {'HTTP_X_GUEST_TOKEN': token}, guest_id

    def test_guest_session_mints_token(self):
        response = self.client.post('/api/guest/session/')
        self.assertEqual(response.status_code, 201)
        self.assertIn('guest_token', response.data)
        self.assertIn('guest_id', response.data)

    def test_analyze_requires_guest_token(self):
        response = self.client.post('/api/analyze/', {'text': 'A' * 50}, format='json')
        self.assertEqual(response.status_code, 401)

    @patch('analysis.views.run_analysis')
    def test_guest_two_ok_third_limited(self, mock_run):
        mock_run.return_value = MOCK_RESULT
        headers, guest_id = self._guest_headers()
        payload = {'text': 'A' * 50}

        r1 = self.client.post('/api/analyze/', payload, format='json', **headers)
        r2 = self.client.post('/api/analyze/', payload, format='json', **headers)
        r3 = self.client.post('/api/analyze/', payload, format='json', **headers)

        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r3.status_code, 200)
        self.assertNotIn('usage', r1.data)
        self.assertTrue(mock_run.call_args_list[0].kwargs['commercial'])
        self.assertTrue(mock_run.call_args_list[1].kwargs['commercial'])
        self.assertFalse(mock_run.call_args_list[2].kwargs['commercial'])

        self.assertEqual(
            UsageEvent.objects.filter(
                guest_id=guest_id,
                status=UsageEvent.STATUS_SUCCESS,
                tier=UsageEvent.TIER_FULL,
            ).count(),
            2,
        )
        self.assertEqual(
            UsageEvent.objects.filter(
                guest_id=guest_id,
                status=UsageEvent.STATUS_SUCCESS,
                tier=UsageEvent.TIER_FREE,
            ).count(),
            1,
        )
        self.assertEqual(mock_run.call_count, 3)

    def test_invalid_guest_token(self):
        response = self.client.post(
            '/api/analyze/',
            {'text': 'A' * 50},
            format='json',
            HTTP_X_GUEST_TOKEN='not-a-valid-token',
        )
        self.assertEqual(response.status_code, 401)

    @patch('analysis.views.run_analysis')
    def test_guest_quota_endpoint(self, mock_run):
        mock_run.return_value = MOCK_RESULT
        headers, _ = self._guest_headers()
        self.client.post('/api/analyze/', {'text': 'A' * 50}, format='json', **headers)
        quota = self.client.get('/api/guest/quota/', **headers)
        self.assertEqual(quota.status_code, 200)
        self.assertEqual(quota.data['used'], 1)
        self.assertEqual(quota.data['limit'], 2)
        self.assertEqual(quota.data['remaining'], 1)
        self.assertEqual(quota.data['full_remaining'], 1)
        self.assertEqual(quota.data['mode'], 'full')
        self.assertIs(quota.data['paused'], False)


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
    ADMIN_EMAILS=['admin@example.com'],
    ADMIN_USER_IDS=[],
)
class AdminUsageApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_admin_requires_auth(self):
        response = self.client.get('/api/admin/usage/summary/')
        self.assertEqual(response.status_code, 401)

    def test_non_admin_forbidden(self):
        user = SupabaseUser(str(uuid4()), 'user@example.com', {'app_metadata': {}})
        self.client.force_authenticate(user=user)
        response = self.client.get('/api/admin/me/')
        self.assertEqual(response.status_code, 403)

    def test_admin_allowlist_ok(self):
        user = SupabaseUser(str(uuid4()), 'admin@example.com', {'app_metadata': {}})
        self.assertTrue(user.is_admin)
        self.client.force_authenticate(user=user)
        me = self.client.get('/api/admin/me/')
        self.assertEqual(me.status_code, 200)
        self.assertTrue(me.data['is_admin'])

        UsageEvent.objects.create(
            guest_id=uuid4(),
            endpoint=UsageEvent.ENDPOINT_ANALYZE,
            status=UsageEvent.STATUS_SUCCESS,
            agents_invoked=3,
            input_chars=100,
        )
        summary = self.client.get('/api/admin/usage/summary/')
        self.assertEqual(summary.status_code, 200)
        self.assertGreaterEqual(summary.data['totals']['requests'], 1)
        self.assertTrue(len(summary.data['guests']) >= 1)

        events = self.client.get('/api/admin/usage/events/')
        self.assertEqual(events.status_code, 200)
        self.assertGreaterEqual(events.data['total'], 1)
