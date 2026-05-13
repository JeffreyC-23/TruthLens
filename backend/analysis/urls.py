# analysis/urls.py — URL routes for the analysis app.
# These are mounted under /api/ by the root urls.py, so the full path is:
#   POST /api/analyze/ → AnalyzeView

from django.urls import path
from .views import AnalyzeView, AnalyzeImageView, AnalyzeUrlView, HealthView

urlpatterns = [
    path('analyze/', AnalyzeView.as_view(), name='analyze'),
    path('analyze-url/', AnalyzeUrlView.as_view(), name='analyze-url'),
    path('analyze-image/', AnalyzeImageView.as_view(), name='analyze-image'),
    path('healthz/', HealthView.as_view(), name='healthz'),
]
