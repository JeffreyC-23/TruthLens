"""Local Settings API — BYOK keys, display name, credits, and spend."""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .services.local_keys import key_status, save_keys
from .services.local_spend import spend_summary


class SettingsStatusView(APIView):
    authentication_classes = []
    permission_classes = []
    throttle_classes = []

    def get(self, request):
        return Response(key_status())


class SettingsKeysView(APIView):
    authentication_classes = []
    permission_classes = []
    throttle_classes = []

    def put(self, request):
        try:
            result = save_keys(request.data if isinstance(request.data, dict) else {})
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)


class SettingsSpendView(APIView):
    authentication_classes = []
    permission_classes = []
    throttle_classes = []

    def get(self, request):
        return Response(spend_summary())
