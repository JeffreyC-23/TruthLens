# analysis/views.py — API views: text analyze, URL fetch + analyze, image analyze, video analyze.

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
from .services.capabilities import VISION_UNAVAILABLE_MESSAGE, vision_available
from .services.orchestrator import (
    run_analysis,
    run_analysis_frames,
    run_analysis_image,
    run_analysis_video,
    run_analysis_video_text,
)
from .services.url_fetch import fetch_page_text
from .services.quota import (
    QuotaExceeded,
    enforce_quota,
    guest_media_limited,
    request_tier,
    resolve_actor,
)
from .services.usage import record_usage_event
from .services.video import MAX_VIDEO_BYTES, VideoExtractError, extract_from_upload, extract_from_url
from .services.video.extract import ALLOWED_CONTENT_TYPES, ALLOWED_EXTENSIONS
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


def _guest_media_block(request):
    """Reject photo and video once a guest has used today's full checks, before any file work."""
    try:
        actor = resolve_actor(request)
    except AuthenticationFailed as exc:
        return Response({'error': str(exc.detail)}, status=status.HTTP_401_UNAUTHORIZED)
    if guest_media_limited(actor):
        return Response(
            {'error': VISION_UNAVAILABLE_MESSAGE},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return None


def _run_billable(request, *, endpoint: str, input_chars: int, runner):
    """Resolve actor, enforce quota, run analysis, record UsageEvent.

    runner receives True when this call may use the commercial models.
    """
    try:
        actor = resolve_actor(request)
    except AuthenticationFailed as exc:
        return Response({'error': str(exc.detail)}, status=status.HTTP_401_UNAUTHORIZED)

    tier = request_tier(actor)
    commercial = tier == UsageEvent.TIER_FULL
    try:
        enforce_quota(actor, tier=tier)
    except QuotaExceeded as exc:
        record_usage_event(
            actor=actor,
            endpoint=endpoint,
            status=UsageEvent.STATUS_LIMITED,
            input_chars=input_chars,
            tier=tier,
        )
        return Response(exc.payload, status=status.HTTP_429_TOO_MANY_REQUESTS)

    try:
        result = runner(commercial)
        fields = _usage_fields(result)
        record_usage_event(
            actor=actor,
            endpoint=endpoint,
            status=UsageEvent.STATUS_SUCCESS,
            input_chars=input_chars,
            tier=tier,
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
            tier=tier,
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
            runner=lambda commercial: run_analysis(text, commercial=commercial),
        )


class AnalyzeUrlView(APIView):
    """POST JSON { url }: fetch page server-side, extract text, run same analysis as article."""

    throttle_classes = [AnalysisAnonRateThrottle]

    def post(self, request):
        serializer = AnalyzeUrlRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        url = serializer.validated_data['url']
        fetched = fetch_page_text(url)
        text, fetch_err = fetched[0], fetched[1]
        page_title = fetched[2] if len(fetched) > 2 else ''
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
        def runner(commercial):
            result = dict(run_analysis(text, commercial=commercial))
            if page_title:
                result['page_title'] = page_title
            return result

        return _run_billable(
            request,
            endpoint=UsageEvent.ENDPOINT_ANALYZE_URL,
            input_chars=len(text),
            runner=runner,
        )


class AnalyzeImageView(APIView):
    """Accept an image file (multipart), run vision agents, return same shape as text analysis."""
    throttle_classes = [AnalysisAnonRateThrottle]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if not vision_available():
            return Response(
                {'error': VISION_UNAVAILABLE_MESSAGE},
                status=status.HTTP_400_BAD_REQUEST,
            )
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
        blocked = _guest_media_block(request)
        if blocked is not None:
            return blocked
        image_bytes = image_file.read()
        image_b64 = base64.b64encode(image_bytes).decode('ascii')
        mime_type = image_file.content_type or 'image/jpeg'
        return _run_billable(
            request,
            endpoint=UsageEvent.ENDPOINT_ANALYZE_IMAGE,
            input_chars=len(image_bytes),
            runner=lambda _commercial: run_analysis_image(image_b64, mime_type),
        )


def _video_content_type(uploaded) -> str:
    raw = getattr(uploaded, 'content_type', '') or ''
    return raw.split(';', 1)[0].strip().lower()


def _video_analysis_text(extraction) -> str:
    """Put the publisher and title in front of the transcript when a URL provided them."""
    lines = []
    channel = (getattr(extraction, 'channel', '') or '').strip()
    title = (getattr(extraction, 'title', '') or '').strip()
    page_url = (getattr(extraction, 'page_url', '') or '').strip()
    description = (getattr(extraction, 'description', '') or '').strip()
    if channel:
        lines.append(f'Publisher: {channel}')
    if title:
        lines.append(f'Title: {title}')
    if page_url:
        lines.append(f'URL: {page_url}')
    if description:
        lines.append(f'Description: {description}')
    body = (extraction.text or '')[:50000]
    if lines:
        header = '\n'.join(lines)
        if body:
            return f'{header}\n\nTranscript:\n{body}'
        return header
    return f'Transcript of a user-submitted video:\n\n{body}'


def _video_public_result(result: dict, extraction) -> dict:
    """Attach the transcript and frame previews without changing the verdict shape."""
    public = dict(result)
    public['video_source'] = extraction.source
    text = (extraction.text or '')[:50000]
    if text:
        public['video_text'] = text
    previews = [base64.b64encode(frame).decode('ascii') for frame in extraction.frames]
    if previews:
        public['preview_frames'] = previews
        public['preview_frame'] = previews[0]
    return public


class AnalyzeVideoView(APIView):
    """
    POST multipart: a `video` file or a `url` field, not both.

    Captions or a local transcript are analyzed as article text. When that text
    is missing, sampled frames go through one multi-image vision call per agent.
    """

    throttle_classes = [AnalysisAnonRateThrottle]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if not vision_available():
            return Response(
                {'error': VISION_UNAVAILABLE_MESSAGE},
                status=status.HTTP_400_BAD_REQUEST,
            )
        video = request.FILES.get('video')
        raw_url = request.data.get('url') or ''
        if not isinstance(raw_url, str):
            raw_url = ''
        raw_url = raw_url.strip()

        if video and raw_url:
            return Response(
                {'error': 'Send a video file or a video link, not both.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not video and not raw_url:
            return Response(
                {'error': 'Send a video file or a video link.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if video:
            suffix = ''
            name = getattr(video, 'name', '') or ''
            if '.' in name:
                suffix = '.' + name.rsplit('.', 1)[-1].lower()
            content_type = _video_content_type(video)
            generic = {'', 'application/octet-stream', 'binary/octet-stream'}
            if suffix not in ALLOWED_EXTENSIONS or (
                content_type not in generic and content_type not in ALLOWED_CONTENT_TYPES
            ):
                return Response(
                    {'error': 'Upload an MP4, WEBM, or MOV video.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if video.size > MAX_VIDEO_BYTES:
                return Response(
                    {'error': 'Video is too large. Maximum size is 80 MB.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        blocked = _guest_media_block(request)
        if blocked is not None:
            return blocked
        try:
            actor = resolve_actor(request)
        except AuthenticationFailed as exc:
            return Response({'error': str(exc.detail)}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            # Video always spends a full check. Guests with none left were rejected above.
            enforce_quota(actor, tier=UsageEvent.TIER_FULL)
        except QuotaExceeded as exc:
            record_usage_event(
                actor=actor,
                endpoint=UsageEvent.ENDPOINT_ANALYZE_VIDEO,
                status=UsageEvent.STATUS_LIMITED,
                input_chars=video.size if video else len(raw_url),
                tier=UsageEvent.TIER_FULL,
            )
            return Response(exc.payload, status=status.HTTP_429_TOO_MANY_REQUESTS)

        try:
            extraction = extract_from_upload(video) if video else extract_from_url(raw_url)
        except VideoExtractError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        text = (extraction.text or '')[:50000]
        images = [
            (base64.b64encode(frame).decode('ascii'), 'image/jpeg')
            for frame in extraction.frames
        ]
        analysis_text = _video_analysis_text(extraction)
        if extraction.kind == 'both':
            def runner(_commercial):
                return _video_public_result(run_analysis_video(analysis_text, images), extraction)

            input_chars = len(text)
        elif extraction.kind == 'text':
            def runner(_commercial):
                return _video_public_result(run_analysis_video_text(analysis_text), extraction)

            input_chars = len(text)
        else:
            def runner(_commercial):
                return _video_public_result(run_analysis_frames(images), extraction)

            input_chars = sum(len(frame) for frame in extraction.frames)

        return _run_billable(
            request,
            endpoint=UsageEvent.ENDPOINT_ANALYZE_VIDEO,
            input_chars=input_chars,
            runner=runner,
        )
