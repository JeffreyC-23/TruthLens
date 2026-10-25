# analysis/guest_views.py — Guest session mint + quota peek.

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import AuthenticationFailed

from .services.guest_token import mint_guest_token
from .services.quota import quota_snapshot, resolve_actor


class GuestSessionView(APIView):
    """Mint a server-signed guest token for anonymous analyze calls."""

    authentication_classes = []
    throttle_classes = []

    def post(self, request):
        token, guest_id, expires_at = mint_guest_token()
        return Response(
            {
                'guest_token': token,
                'guest_id': str(guest_id),
                'expires_at': expires_at.isoformat().replace('+00:00', 'Z'),
            },
            status=status.HTTP_201_CREATED,
        )


class GuestQuotaView(APIView):
    """Return today's guest (or user) analyze quota snapshot."""

    throttle_classes = []

    def get(self, request):
        try:
            actor = resolve_actor(request)
        except AuthenticationFailed as exc:
            return Response({'error': str(exc.detail)}, status=status.HTTP_401_UNAUTHORIZED)
        return Response(quota_snapshot(actor), status=status.HTTP_200_OK)
