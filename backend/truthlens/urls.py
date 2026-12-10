# truthlens/urls.py — Root URL configuration for the Django project.
# API routes live under /api/. Desktop builds also serve the React SPA.

from pathlib import Path
import mimetypes

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponseNotFound
from django.urls import path, include, re_path
from django.views.decorators.http import require_GET


@require_GET
def spa_serve(request, asset_path=''):
    """Serve built frontend files; fall back to index.html for client routes."""
    dist = Path(getattr(settings, 'FRONTEND_DIST_DIR', '') or '')
    if not dist.is_dir():
        return HttpResponseNotFound('Frontend build not found. Re-run package setup.')

    dist_resolved = dist.resolve()
    if asset_path:
        candidate = (dist / asset_path).resolve()
        try:
            candidate.relative_to(dist_resolved)
        except ValueError as exc:
            raise Http404() from exc
        if candidate.is_file():
            content_type, _ = mimetypes.guess_type(str(candidate))
            return FileResponse(
                candidate.open('rb'),
                content_type=content_type or 'application/octet-stream',
            )

    index = dist_resolved / 'index.html'
    if not index.is_file():
        return HttpResponseNotFound('Frontend index.html missing.')
    return FileResponse(index.open('rb'), content_type='text/html')


urlpatterns = [
    path('api/', include('analysis.urls')),
]

if getattr(settings, 'SERVE_FRONTEND', False):
    urlpatterns += [
        re_path(r'^(?P<asset_path>.*)$', spa_serve),
    ]
