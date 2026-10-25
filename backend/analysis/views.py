# analysis/views.py — API views: text analyze, URL fetch + analyze, image analyze.

import base64
import logging
from decimal import Decimal

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.exceptions import AuthenticationFailed

from .throttles import AnalysisAnonRateThrottle

from .serializers import AnalyzeRequestSerializer, AnalyzeUrlRequestSerializer
from .services.orchestrator import run_analysis, run_analysis_image
from .services.url_fetch import fetch_page_text
from .services.quota import QuotaExceeded, enforce_quota, resolve_actor
from .services.usage import record_usage_event
from .models import UsageEvent

MIN_EXTRACTED_TEXT_LEN = 50

ALLOWED_IMAGE_TYPES = {'image/png', 'image/jpeg', 'image/jpg', 'image/webp'}
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB

# Module-level logger — writes errors to the Django log (server-side only, never sent to browser).
logger = logging.getLogger(__name__)


def _usage_fields(result: dict) -> dict:
    usage = (result or {}).get('usage') or {}
    cost_raw = usage.get('estimated_cost_usd')
    cost = None
    if cost_raw is not None and cost_raw != '':
        try:
            cost = Decimal(str(cost_raw))
        except Exception:
            cost = None
    return {
        'agents_invoked': int(usage.get('agents_invoked') or 0),
        'tokens_input': usage.get('tokens_input'),
        'tokens_output': usage.get('tokens_output'),
        'estimated_cost_usd': cost,
        'provider_breakdown': usage.get('provider_breakdown') or {},
    }


def _run_billable(request, *, endpoint: str, input_chars: int, runner):
    """Resolve actor, enforce quota, run LLM, record UsageEvent."""
    try:
        actor = resolve_actor(request)
    except AuthenticationFailed as exc:
        return Response({'error': str(exc.detail)}, status=status.HTTP_401_UNAUTHORIZED)

    try:
        enforce_quota(actor)
    except QuotaExceeded as exc:
        record_usage_event(
            actor=actor,
            endpoint=endpoint,
            status=UsageEvent.STATUS_LIMITED,
            input_chars=input_chars,
        )
        return Response(exc.payload, status=status.HTTP_429_TOO_MANY_REQUESTS)

    try:
        result = runner()
        fields = _usage_fields(result)
        record_usage_event(
            actor=actor,
            endpoint=endpoint,
            status=UsageEvent.STATUS_SUCCESS,
            input_chars=input_chars,
            **fields,
        )
        # Do not expose internal usage metering on the public analyze response.
        public = {k: v for k, v in result.items() if k != 'usage'}
        return Response(public, status=status.HTTP_200_OK)
    except Exception as e:
        logger.exception('Analysis failed: %s', e)
        record_usage_event(
            actor=actor,
            endpoint=endpoint,
            status=UsageEvent.STATUS_ERROR,
            input_chars=input_chars,
        )
        return Response(
            {'error': 'Analysis failed. Please try again later.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


class AnalyzeView(APIView):
    # Stricter AI-specific rate limit (DEFAULT_THROTTLE_RATES['analysis_anon']).
    # DRF automatically returns 429 Too Many Requests when the limit is exceeded.
    throttle_classes = [AnalysisAnonRateThrottle]

    def post(self, request):
        serializer = AnalyzeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        text = serializer.validated_data['text']
        return _run_billable(
            request,
            endpoint=UsageEvent.ENDPOINT_ANALYZE,
            input_chars=len(text),
            runner=lambda: run_analysis(text),
        )


class AnalyzeUrlView(APIView):
    """POST JSON { url }: fetch page server-side, extract text, run same analysis as article."""

    throttle_classes = [AnalysisAnonRateThrottle]

    def post(self, request):
        serializer = AnalyzeUrlRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        url = serializer.validated_data['url']
        text, fetch_err = fetch_page_text(url)
        if fetch_err:
            return Response({'error': fetch_err}, status=status.HTTP_400_BAD_REQUEST)
        if not text or len(text.strip()) < MIN_EXTRACTED_TEXT_LEN:
            return Response(
                {
                    'error': (
                        'Not enough readable text was found on this page. '
                        'Try the Article tab and paste the text instead.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(text) > 50000:
            text = text[:50000]
        return _run_billable(
            request,
            endpoint=UsageEvent.ENDPOINT_ANALYZE_URL,
            input_chars=len(text),
            runner=lambda: run_analysis(text),
        )


class AnalyzeImageView(APIView):
    """Accept an image file (multipart), run vision agents, return same shape as text analysis."""
    throttle_classes = [AnalysisAnonRateThrottle]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        image_file = request.FILES.get('image')
        if not image_file:
            return Response(
                {'error': 'No image provided. Send a field named "image" with the file.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if image_file.content_type not in ALLOWED_IMAGE_TYPES:
            return Response(
                {'error': f'Invalid file type. Allowed: {", ".join(ALLOWED_IMAGE_TYPES)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if image_file.size > MAX_IMAGE_SIZE:
            return Response(
                {'error': 'Image too large. Maximum size is 10 MB.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        image_bytes = image_file.read()
        image_b64 = base64.b64encode(image_bytes).decode('ascii')
        mime_type = image_file.content_type or 'image/jpeg'
        return _run_billable(
            request,
            endpoint=UsageEvent.ENDPOINT_ANALYZE_IMAGE,
            input_chars=len(image_bytes),
            runner=lambda: run_analysis_image(image_b64, mime_type),
        )
