# analysis/urls.py — URL routes for the analysis app.
# These are mounted under /api/ by the root urls.py, so the full path is:
#   POST /api/analyze/ → AnalyzeView

from django.urls import path
from .admin_views import (
    AdminAccountHoldView,
    AdminMeView,
    AdminUsageEventsView,
    AdminUsageSummaryView,
)
from .conversation_views import (
    ConversationDetailView,
    ConversationFollowupView,
    ConversationListCreateView,
)
from .guest_views import GuestQuotaView, GuestSessionView
from .settings_views import SettingsKeysView, SettingsSpendView, SettingsStatusView
from .media_views import LocalMediaUploadView, local_media_file
from .views import AnalyzeView, AnalyzeImageView, AnalyzeUrlView, AnalyzeVideoView

urlpatterns = [
    path('analyze/', AnalyzeView.as_view(), name='analyze'),
    path('analyze-url/', AnalyzeUrlView.as_view(), name='analyze-url'),
    path('analyze-image/', AnalyzeImageView.as_view(), name='analyze-image'),
    path('analyze-video/', AnalyzeVideoView.as_view(), name='analyze-video'),
    path('media/', LocalMediaUploadView.as_view(), name='local-media-upload'),
    path('media/<str:filename>/', local_media_file, name='local-media-file'),
    path('settings/status/', SettingsStatusView.as_view(), name='settings-status'),
    path('settings/keys/', SettingsKeysView.as_view(), name='settings-keys'),
    path('settings/spend/', SettingsSpendView.as_view(), name='settings-spend'),
    path('guest/session/', GuestSessionView.as_view(), name='guest-session'),
    path('guest/quota/', GuestQuotaView.as_view(), name='guest-quota'),
    path('admin/me/', AdminMeView.as_view(), name='admin-me'),
    path('admin/usage/summary/', AdminUsageSummaryView.as_view(), name='admin-usage-summary'),
    path('admin/usage/events/', AdminUsageEventsView.as_view(), name='admin-usage-events'),
    path('admin/holds/', AdminAccountHoldView.as_view(), name='admin-holds'),
    path('conversations/', ConversationListCreateView.as_view(), name='conversations'),
    path('conversations/<uuid:pk>/', ConversationDetailView.as_view(), name='conversation-detail'),
    path(
        'conversations/<uuid:pk>/messages/',
        ConversationFollowupView.as_view(),
        name='conversation-followup',
    ),
]
