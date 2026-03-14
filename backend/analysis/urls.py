# analysis/urls.py — URL routes for the analysis app.
# These are mounted under /api/ by the root urls.py, so the full path is:
#   POST /api/analyze/ → AnalyzeView

from django.urls import path
from .views import AnalyzeView, AnalyzeImageView

urlpatterns = [
    path('analyze/', AnalyzeView.as_view(), name='analyze'),
    path('analyze-image/', AnalyzeImageView.as_view(), name='analyze-image'),
]
