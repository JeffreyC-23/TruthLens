# truthlens/urls.py — Root URL configuration for the Django project.
# Django reads this file first when routing any incoming HTTP request.
# All API routes are delegated to the analysis app's own urls.py.

from django.urls import path, include

urlpatterns = [
    # Any request to /api/... is forwarded to analysis/urls.py for further routing.
    # Example: POST /api/analyze/ → analysis.urls → AnalyzeView
    path('api/', include('analysis.urls')),
]
