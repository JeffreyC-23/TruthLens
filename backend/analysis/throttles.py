from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class AnalysisAnonRateThrottle(AnonRateThrottle):
    """
    Stricter rate limit for AI analysis endpoints (cost-heavy).
    Reads from DEFAULT_THROTTLE_RATES['analysis_anon'], configurable
    via THROTTLE_AI_RATE env var (default: 3/minute).
    """
    scope = 'analysis_anon'


class AnalysisUserRateThrottle(UserRateThrottle):
    """Per-authenticated-user cap for follow-ups (higher than anonymous AI)."""

    scope = 'analysis_user'
