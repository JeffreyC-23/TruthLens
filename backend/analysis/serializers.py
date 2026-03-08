# analysis/serializers.py — Input validation for API requests.
# Serializers in DRF act like forms — they validate and clean incoming data
# before it reaches the view. If validation fails, DRF returns a 400 error
# automatically with the error messages defined here.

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
