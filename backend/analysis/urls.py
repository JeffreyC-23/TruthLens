# analysis/urls.py — URL routes for the analysis app.
# These are mounted under /api/ by the root urls.py, so the full path is:
#   POST /api/analyze/ → AnalyzeView

from django.urls import path
from .views import AnalyzeView

urlpatterns = [
    # .as_view() converts the class-based AnalyzeView into a callable that Django can route to.
    # The name='analyze' lets us reference this URL by name elsewhere in Django if needed.
    path('analyze/', AnalyzeView.as_view(), name='analyze'),
]
