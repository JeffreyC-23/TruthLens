# analysis/serializers.py — Input validation for API requests.
# Serializers in DRF act like forms — they validate and clean incoming data
# before it reaches the view. If validation fails, DRF returns a 400 error
# automatically with the error messages defined here.

import re
from urllib.parse import urlparse

from rest_framework import serializers


class AnalyzeRequestSerializer(serializers.Serializer):
    # The only field we accept: the raw article text.
    # DRF will reject the request before it reaches the view if:
    #   - "text" is missing from the request body
    #   - "text" is an empty string
    #   - "text" is shorter than 50 characters (too short to analyze meaningfully)
    #   - "text" is longer than 50,000 characters (protects against abuse)
    text = serializers.CharField(
        min_length=50,
        max_length=50000,
        error_messages={
            'min_length': 'Article text must be at least 50 characters.',
            'max_length': 'Article text must be under 50,000 characters.',
            'blank': 'Article text cannot be blank.',
            'required': 'A "text" field is required.',
        }
    )


class AnalyzeUrlRequestSerializer(serializers.Serializer):
    """User-submitted page URL; normalized to include https:// when omitted."""

    url = serializers.CharField(
        max_length=2048,
        trim_whitespace=True,
        error_messages={
            'required': 'A "url" field is required.',
            'blank': 'URL cannot be blank.',
            'max_length': 'URL is too long.',
        },
    )

    def validate_url(self, value: str) -> str:
        v = (value or '').strip()
        if not v:
            raise serializers.ValidationError('Enter a URL.')
        # Reject explicit non-http/https schemes (ftp://, file://, etc.) before normalizing.
        if re.match(r'^[a-zA-Z][a-zA-Z0-9+\-.]*://', v) and not re.match(r'^https?://', v, re.I):
            raise serializers.ValidationError(
                'Enter a valid URL (e.g. https://example.com/news/article).'
            )
        if not re.match(r'^https?://', v, re.I):
            v = 'https://' + v.lstrip('/')
        parsed = urlparse(v)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc:
            raise serializers.ValidationError(
                'Enter a valid URL (e.g. https://example.com/news/article).'
            )
        return v
