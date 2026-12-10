# Guest full checks fall back to Evidence. Continuous use pauses until an admin resumes it.

from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from analysis.authentication import SupabaseUser
from analysis.models import AccountHold, UsageEvent
from analysis.services.capabilities import VISION_UNAVAILABLE_MESSAGE
from analysis.services.guest_token import mint_guest_token
from analysis.services.orchestrator import _configured_text_agents
from analysis.services import orchestrator
from analysis.services.quota import PAUSE_MESSAGE
from analysis.tests.test_guest_quota_usage import MOCK_RESULT


_ALLOW_THROTTLE = patch(
    'analysis.throttles.AnalysisAnonRateThrottle.allow_request',
    return_value=True,
)


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
    GUEST_DAILY_ANALYZE_LIMIT=2,
    USER_DAILY_ANALYZE_LIMIT=50,
    IP_DAILY_ANALYZE_LIMIT=100,
    BURST_ANALYZE_LIMIT=8,
    BURST_WINDOW_SECONDS=600,
    ADMIN_EMAILS=['admin@example.com'],
    ADMIN_USER_IDS=[],
    OPENAI_API_KEY='test-openai-key',
    GEMINI_API_KEY='',
    ANTHROPIC_API_KEY='',
)
class GuestFallbackTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _ALLOW_THROTTLE.start()

    @classmethod
    def tearDownClass(cls):
        _ALLOW_THROTTLE.stop()
        super().tearDownClass()

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def _guest(self):
        token, guest_id, _ = mint_guest_token()
        return {'HTTP_X_GUEST_TOKEN': token}, guest_id

    def _text(self, headers):
        return self.client.post('/api/analyze/', {'text': 'A' * 50}, format='json', **headers)

    @patch('analysis.views.run_analysis')
    def test_third_text_is_evidence_only_and_keeps_the_two_full_checks(self, mock_run):
        mock_run.return_value = {**MOCK_RESULT, 'free_check_only': True}
        headers, guest_id = self._guest()
        self.assertEqual(self._text(headers).status_code, 200)
        self.assertEqual(self._text(headers).status_code, 200)

        quota = self.client.get('/api/guest/quota/', **headers)
        self.assertEqual(quota.status_code, 200)
        self.assertEqual(quota.data['mode'], 'free_check')
        self.assertEqual(quota.data['full_remaining'], 0)
        self.assertIs(quota.data['vision'], False)

        third = self._text(headers)
        self.assertEqual(third.status_code, 200)
        self.assertTrue(third.data['free_check_only'])
        self.assertFalse(mock_run.call_args.kwargs['commercial'])
        self.assertEqual(
            UsageEvent.objects.filter(guest_id=guest_id, tier=UsageEvent.TIER_FULL).count(),
            2,
        )
        self.assertEqual(
            UsageEvent.objects.filter(guest_id=guest_id, tier=UsageEvent.TIER_FREE).count(),
            1,
        )

        again = self.client.get('/api/guest/quota/', **headers)
        self.assertEqual(again.data['full_remaining'], 0)
        self.assertEqual(again.data['used'], 2)

    @patch('analysis.views.fetch_page_text', return_value=('B' * 80, None, 'Story'))
    @patch('analysis.views.run_analysis')
    def test_third_url_is_evidence_only(self, mock_run, _fetch):
        mock_run.return_value = MOCK_RESULT
        headers, _guest_id = self._guest()
        self.assertEqual(self._text(headers).status_code, 200)
        self.assertEqual(self._text(headers).status_code, 200)
        response = self.client.post(
            '/api/analyze-url/',
            {'url': 'https://example.com/story'},
            format='json',
            **headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(mock_run.call_args.kwargs['commercial'])

    @patch('analysis.views.run_analysis_image')
    @patch('analysis.views.run_analysis')
    def test_third_photo_is_rejected_before_the_vision_model(self, mock_text, mock_image):
        mock_text.return_value = MOCK_RESULT
        headers, _guest_id = self._guest()
        self.assertEqual(self._text(headers).status_code, 200)
        self.assertEqual(self._text(headers).status_code, 200)
        upload = SimpleUploadedFile('shot.png', b'png-bytes', content_type='image/png')
        photo = self.client.post('/api/analyze-image/', {'image': upload}, format='multipart', **headers)
        self.assertEqual(photo.status_code, 400)
        self.assertEqual(photo.data['error'], VISION_UNAVAILABLE_MESSAGE)
        mock_image.assert_not_called()

    @patch('analysis.views.extract_from_url')
    @patch('analysis.views.run_analysis')
    def test_third_video_is_rejected_before_extract(self, mock_run, mock_extract):
        mock_run.return_value = MOCK_RESULT
        headers, _guest_id = self._guest()
        self.assertEqual(self._text(headers).status_code, 200)
        self.assertEqual(self._text(headers).status_code, 200)
        video = self.client.post(
            '/api/analyze-video/',
            {'url': 'https://example.com/watch?v=1'},
            format='multipart',
            **headers,
        )
        self.assertEqual(video.status_code, 400)
        self.assertEqual(video.data['error'], VISION_UNAVAILABLE_MESSAGE)
        mock_extract.assert_not_called()
        self.assertEqual(mock_run.call_count, 2)

    def test_yesterdays_full_check_does_not_count(self):
        _headers, guest_id = self._guest()
        event = UsageEvent.objects.create(
            guest_id=guest_id,
            endpoint=UsageEvent.ENDPOINT_ANALYZE,
            status=UsageEvent.STATUS_SUCCESS,
            tier=UsageEvent.TIER_FULL,
        )
        UsageEvent.objects.filter(pk=event.pk).update(
            created_at=timezone.now() - timedelta(days=1),
        )
        quota = self.client.get('/api/guest/quota/', **_headers)
        self.assertEqual(quota.data['full_remaining'], 2)
        self.assertEqual(quota.data['mode'], 'full')

    def test_commercial_false_leaves_only_the_evidence_agent(self):
        agents = _configured_text_agents(commercial=False)
        self.assertEqual(agents, [orchestrator.evidence_analyze])
        full = _configured_text_agents(commercial=True)
        self.assertIn(orchestrator.gpt_analyze, full)
        self.assertIn(orchestrator.evidence_analyze, full)


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
    GUEST_DAILY_ANALYZE_LIMIT=2,
    USER_DAILY_ANALYZE_LIMIT=50,
    IP_DAILY_ANALYZE_LIMIT=100,
    BURST_ANALYZE_LIMIT=8,
    BURST_WINDOW_SECONDS=600,
    ADMIN_EMAILS=['admin@example.com'],
    ADMIN_USER_IDS=[],
    OPENAI_API_KEY='test-openai-key',
    GEMINI_API_KEY='',
    ANTHROPIC_API_KEY='',
)
class SignedInAndPauseTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _ALLOW_THROTTLE.start()

    @classmethod
    def tearDownClass(cls):
        _ALLOW_THROTTLE.stop()
        super().tearDownClass()

    def setUp(self):
        cache.clear()

    def _admin(self):
        client = APIClient()
        client.force_authenticate(user=SupabaseUser(str(uuid4()), 'admin@example.com', {'app_metadata': {}}))
        return client

    @patch('analysis.views.run_analysis')
    def test_signed_in_user_stays_on_the_full_path(self, mock_run):
        mock_run.return_value = MOCK_RESULT
        user = SupabaseUser(str(uuid4()), 'member@example.com', {'app_metadata': {}})
        client = APIClient()
        client.force_authenticate(user=user)
        for _ in range(3):
            response = client.post('/api/analyze/', {'text': 'A' * 50}, format='json')
            self.assertEqual(response.status_code, 200)
        self.assertEqual(mock_run.call_count, 3)
        for call in mock_run.call_args_list:
            self.assertTrue(call.kwargs['commercial'])
        self.assertEqual(
            UsageEvent.objects.filter(user_id=user.id, tier=UsageEvent.TIER_FULL).count(),
            3,
        )
        quota = client.get('/api/guest/quota/')
        self.assertEqual(quota.data['identity'], 'user')
        self.assertEqual(quota.data['mode'], 'full')
        self.assertEqual(quota.data['full_remaining'], 47)

    @patch('analysis.views.run_analysis')
    def test_signed_in_burst_pauses_until_admin_resumes(self, mock_run):
        mock_run.return_value = MOCK_RESULT
        user = SupabaseUser(str(uuid4()), 'member@example.com', {'app_metadata': {}})
        client = APIClient()
        client.force_authenticate(user=user)
        for _ in range(8):
            UsageEvent.objects.create(
                user_id=user.id,
                endpoint=UsageEvent.ENDPOINT_ANALYZE,
                status=UsageEvent.STATUS_SUCCESS,
                tier=UsageEvent.TIER_FULL,
            )
        blocked = client.post('/api/analyze/', {'text': 'A' * 50}, format='json')
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.data['error'], PAUSE_MESSAGE)
        mock_run.assert_not_called()

        admin = self._admin()
        resumed = admin.post(
            '/api/admin/holds/',
            {'action': 'resume', 'user_id': str(user.id)},
            format='json',
        )
        self.assertEqual(resumed.status_code, 200)
        allowed = client.post('/api/analyze/', {'text': 'A' * 50}, format='json')
        self.assertEqual(allowed.status_code, 200)
        self.assertTrue(mock_run.call_args.kwargs['commercial'])

    @override_settings(GUEST_DAILY_ANALYZE_LIMIT=50)
    @patch('analysis.views.run_analysis')
    def test_burst_pauses_until_admin_resumes(self, mock_run):
        mock_run.return_value = MOCK_RESULT
        token, guest_id, _ = mint_guest_token()
        headers = {'HTTP_X_GUEST_TOKEN': token}
        guest = APIClient()
        for _ in range(8):
            UsageEvent.objects.create(
                guest_id=guest_id,
                endpoint=UsageEvent.ENDPOINT_ANALYZE,
                status=UsageEvent.STATUS_SUCCESS,
                tier=UsageEvent.TIER_FULL,
            )
        blocked = guest.post('/api/analyze/', {'text': 'A' * 50}, format='json', **headers)
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.data['error'], PAUSE_MESSAGE)
        mock_run.assert_not_called()
        hold = AccountHold.objects.get(guest_id=guest_id)
        self.assertEqual(hold.status, AccountHold.STATUS_PAUSED)
        self.assertTrue(hold.automatic)

        admin = self._admin()
        summary = admin.get('/api/admin/usage/summary/')
        row = next(item for item in summary.data['guests'] if item['guest_id'] == str(guest_id))
        self.assertTrue(row['paused'])

        resumed = admin.post(
            '/api/admin/holds/',
            {'action': 'resume', 'guest_id': str(guest_id)},
            format='json',
        )
        self.assertEqual(resumed.status_code, 200)
        self.assertFalse(resumed.data['paused'])
        hold.refresh_from_db()
        self.assertEqual(hold.status, AccountHold.STATUS_ACTIVE)

        allowed = guest.post('/api/analyze/', {'text': 'A' * 50}, format='json', **headers)
        self.assertEqual(allowed.status_code, 200)
        self.assertTrue(mock_run.call_args.kwargs['commercial'])

    @patch('analysis.views.run_analysis')
    def test_manual_pause_blocks_a_guest_until_resume(self, mock_run):
        mock_run.return_value = MOCK_RESULT
        token, guest_id, _ = mint_guest_token()
        headers = {'HTTP_X_GUEST_TOKEN': token}
        guest = APIClient()
        admin = self._admin()
        paused = admin.post(
            '/api/admin/holds/',
            {'action': 'pause', 'guest_id': str(guest_id)},
            format='json',
        )
        self.assertEqual(paused.status_code, 200)
        self.assertTrue(paused.data['paused'])
        self.assertFalse(paused.data['automatic'])

        blocked = guest.post('/api/analyze/', {'text': 'A' * 50}, format='json', **headers)
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.data['error'], PAUSE_MESSAGE)
        mock_run.assert_not_called()

        admin.post('/api/admin/holds/', {'action': 'resume', 'guest_id': str(guest_id)}, format='json')
        allowed = guest.post('/api/analyze/', {'text': 'A' * 50}, format='json', **headers)
        self.assertEqual(allowed.status_code, 200)
        mock_run.assert_called_once()

    def test_non_admin_cannot_pause(self):
        client = APIClient()
        client.force_authenticate(user=SupabaseUser(str(uuid4()), 'member@example.com', {'app_metadata': {}}))
        response = client.post(
            '/api/admin/holds/',
            {'action': 'pause', 'guest_id': str(uuid4())},
            format='json',
        )
        self.assertEqual(response.status_code, 403)
