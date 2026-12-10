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
        if not re.match(r'^https?://', v, re.I):
            v = 'https://' + v.lstrip('/')
        parsed = urlparse(v)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc:
            raise serializers.ValidationError(
                'Enter a valid URL (e.g. https://example.com/news/article).'
            )
        return v


def _clean_preview_paths(paths) -> list[str]:
    """Keep stored file paths. Reject anything that could leave the media folder."""
    cleaned = []
    for path in paths or []:
        value = str(path or '').strip()
        if not value:
            continue
        if '..' in value or '\\' in value or value.startswith('/') or '://' in value:
            raise serializers.ValidationError({'preview_paths': 'Invalid media path.'})
        cleaned.append(value)
    return cleaned[:4]


class CreateConversationSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')
    page_title = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')
    input_type = serializers.ChoiceField(choices=['article', 'url', 'image', 'video'])
    content = serializers.CharField(required=False, allow_blank=True, default='', max_length=50000)
    input_url = serializers.CharField(required=False, allow_blank=True, default='', max_length=2048)
    image_path = serializers.CharField(required=False, allow_blank=True, default='', max_length=512)
    preview_paths = serializers.ListField(
        child=serializers.CharField(max_length=512),
        required=False,
        default=list,
        max_length=4,
    )
    consensus = serializers.JSONField()
    individual = serializers.JSONField()

    def validate(self, attrs):
        input_type = attrs['input_type']
        content = (attrs.get('content') or '').strip()
        input_url = (attrs.get('input_url') or '').strip()
        if input_type == 'article' and len(content) < 1:
            raise serializers.ValidationError({'content': 'Article content is required.'})
        if input_type == 'url' and not input_url:
            raise serializers.ValidationError({'input_url': 'A URL is required.'})
        if input_type == 'video' and not content and not input_url:
            raise serializers.ValidationError({'content': 'Video content or a link is required.'})
        if not isinstance(attrs.get('consensus'), dict):
            raise serializers.ValidationError({'consensus': 'Must be an object.'})
        if not isinstance(attrs.get('individual'), list):
            raise serializers.ValidationError({'individual': 'Must be a list of agent results.'})
        attrs['content'] = content
        attrs['input_url'] = input_url
        attrs['image_path'] = (attrs.get('image_path') or '').strip()
        attrs['page_title'] = (attrs.get('page_title') or '').strip()
        attrs['preview_paths'] = _clean_preview_paths(attrs.get('preview_paths'))
        return attrs


class RenameConversationSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, trim_whitespace=True)


class FollowupMessageSerializer(serializers.Serializer):
    content = serializers.CharField(min_length=1, max_length=4000, trim_whitespace=True)
