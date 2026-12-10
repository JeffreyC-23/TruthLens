"""Local Settings API — BYOK key status and save (desktop / open-source release)."""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .services.local_keys import key_status, save_keys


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
