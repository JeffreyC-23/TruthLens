"""Store and serve analysis images for the desktop app.

The hosted app keeps photos in Supabase. Desktop has no Supabase account, so
the file lives next to the local database and the thread loads it from here.
"""

from __future__ import annotations

import mimetypes
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponseNotFound
from django.views.decorators.http import require_GET
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

ALLOWED_IMAGE_TYPES = {
    'image/png': '.png',
    'image/jpeg': '.jpg',
    'image/jpg': '.jpg',
    'image/webp': '.webp',
}
MAX_IMAGE_SIZE = 10 * 1024 * 1024
_STORED_NAME = re.compile(r'^[0-9a-f]{32}\.(png|jpg|webp)$')


def media_root() -> Path:
    configured = getattr(settings, 'ANALYSIS_MEDIA_ROOT', None)
    if configured:
        return Path(configured)
    return Path(settings.BASE_DIR) / 'analysis-images'


class LocalMediaUploadView(APIView):
    """POST /api/media/ — save one image and return its local path."""

    authentication_classes = []
    permission_classes = []
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if not getattr(settings, 'DESKTOP_MODE', False):
            return Response({'error': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        upload = request.FILES.get('image')
        if upload is None:
            return Response({'error': 'Send an image file.'}, status=status.HTTP_400_BAD_REQUEST)
        content_type = (getattr(upload, 'content_type', '') or '').split(';', 1)[0].strip().lower()
        extension = ALLOWED_IMAGE_TYPES.get(content_type)
        if extension is None:
            return Response(
                {'error': 'Upload a PNG, JPEG, or WEBP image.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        size = int(getattr(upload, 'size', 0) or 0)
        if size <= 0:
            return Response({'error': 'The image file is empty.'}, status=status.HTTP_400_BAD_REQUEST)
        if size > MAX_IMAGE_SIZE:
            return Response(
                {'error': 'Image too large. Maximum size is 10 MB.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        root = media_root()
        root.mkdir(parents=True, exist_ok=True)
        name = f'{uuid.uuid4().hex}{extension}'
        dest = root / name
        with dest.open('wb') as handle:
            for chunk in upload.chunks():
                handle.write(chunk)
        return Response({'image_path': f'local/{name}'})


def _missing():
    return HttpResponseNotFound('Not found.')


@require_GET
def local_media_file(request, filename: str):
    """GET /api/media/<filename>/ — serve one stored image, or 404."""
    if not getattr(settings, 'DESKTOP_MODE', False):
        return _missing()
    if not _STORED_NAME.match(filename or ''):
        return _missing()
    root = media_root().resolve()
    path = (root / filename).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return _missing()
    if not path.is_file():
        return _missing()
    content_type, _encoding = mimetypes.guess_type(path.name)
    return FileResponse(path.open('rb'), content_type=content_type or 'application/octet-stream')
