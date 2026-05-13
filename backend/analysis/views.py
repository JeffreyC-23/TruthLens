# analysis/views.py — API views: text analyze, URL fetch + analyze, image analyze.

import base64
import logging

from django.db import connection
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser

from .throttles import AnalysisAnonRateThrottle

from .serializers import AnalyzeRequestSerializer, AnalyzeUrlRequestSerializer
from .services.orchestrator import run_analysis, run_analysis_image
from .services.url_fetch import fetch_page_text

class HealthView(APIView):
    """GET /api/healthz/ — liveness check for load balancers and monitoring."""

    def get(self, request):
        try:
            connection.ensure_connection()
            db_ok = True
        except Exception:
            db_ok = False
        payload = {'status': 'ok' if db_ok else 'degraded', 'db': db_ok}
        http_status = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
        return Response(payload, status=http_status)


MIN_EXTRACTED_TEXT_LEN = 50

ALLOWED_IMAGE_TYPES = {'image/png', 'image/jpeg', 'image/jpg', 'image/webp'}
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB

# Module-level logger — writes errors to the Django log (server-side only, never sent to browser).
logger = logging.getLogger(__name__)


class AnalyzeView(APIView):
    # Stricter AI-specific rate limit (DEFAULT_THROTTLE_RATES['analysis_anon']).
    # DRF automatically returns 429 Too Many Requests when the limit is exceeded.
    throttle_classes = [AnalysisAnonRateThrottle]

    def post(self, request):
        # Step 1: Validate the incoming request body using our serializer.
        # request.data is the parsed JSON body from the frontend.
        serializer = AnalyzeRequestSerializer(data=request.data)

        # If validation fails (e.g., text too short, missing field),
        # return a 400 Bad Request with the specific error messages.
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Step 2: Extract the cleaned, validated text from the serializer.
        # We use validated_data (not request.data) to ensure it's been sanitized.
        text = serializer.validated_data['text']

        # Step 3: Pass the text to the orchestrator, which decides which AI agent(s) to run.
        # In MVP this calls gpt_agent directly. In multi-agent mode, it fans out to all agents.
        try:
            result = run_analysis(text)
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            # Log the full error server-side so developers can debug it,
            # but never send internal details (stack traces, API keys) to the browser.
            logger.exception('Analysis failed: %s', e)
            return Response(
                {'error': 'Analysis failed. Please try again later.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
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
        try:
            result = run_analysis(text)
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception('URL analysis failed: %s', e)
            return Response(
                {'error': 'Analysis failed. Please try again later.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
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
        try:
            image_bytes = image_file.read()
            image_b64 = base64.b64encode(image_bytes).decode('ascii')
            mime_type = image_file.content_type or 'image/jpeg'
            result = run_analysis_image(image_b64, mime_type)
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception('Image analysis failed: %s', e)
            return Response(
                {'error': 'Analysis failed. Please try again later.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
