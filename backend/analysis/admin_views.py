# analysis/admin_views.py — Admin-only usage metering APIs.

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from django.db.models import Count, Max, Q, Sum
from django.db.models.functions import Coalesce
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AccountHold, UsageEvent
from .permissions import IsAdmin
from .services.quota import pause_subject, resume_subject


def _parse_date(value: str | None, *, end_of_day: bool = False):
    if not value:
        return None
    try:
        if 'T' in value:
            dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        else:
            dt = datetime.strptime(value, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            if end_of_day:
                dt = dt.replace(hour=23, minute=59, second=59, microsecond=999999)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def _filtered_events(request):
    qs = UsageEvent.objects.all()
    start = _parse_date(request.query_params.get('from'))
    end = _parse_date(request.query_params.get('to'), end_of_day=True)
    if start:
        qs = qs.filter(created_at__gte=start)
    if end:
        qs = qs.filter(created_at__lte=end)
    return qs


class AdminMeView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return Response({
            'is_admin': True,
            'email': getattr(request.user, 'email', '') or '',
            'user_id': str(request.user.id),
        })


class AdminUsageSummaryView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        qs = _filtered_events(request)
        counted = qs.filter(status__in=[UsageEvent.STATUS_SUCCESS, UsageEvent.STATUS_ERROR])

        totals = {
            'requests': counted.count(),
            'limited': qs.filter(status=UsageEvent.STATUS_LIMITED).count(),
            'estimated_cost_usd': str(
                counted.aggregate(total=Coalesce(Sum('estimated_cost_usd'), Decimal('0')))['total']
                or Decimal('0')
            ),
            'by_endpoint': {},
        }
        for row in counted.values('endpoint').annotate(c=Count('id')):
            totals['by_endpoint'][row['endpoint']] = row['c']

        paused_rows = AccountHold.objects.filter(status=AccountHold.STATUS_PAUSED)
        paused_users = {
            str(uid) for uid in paused_rows.exclude(user_id__isnull=True).values_list('user_id', flat=True)
        }
        paused_guests = {
            str(gid) for gid in paused_rows.exclude(guest_id__isnull=True).values_list('guest_id', flat=True)
        }

        users = []
        user_rows = (
            counted.filter(user_id__isnull=False)
            .values('user_id', 'email')
            .annotate(
                requests=Count('id'),
                estimated_cost_usd=Coalesce(Sum('estimated_cost_usd'), Decimal('0')),
                last_active_at=Max('created_at'),
                analyze=Count('id', filter=Q(endpoint=UsageEvent.ENDPOINT_ANALYZE)),
                analyze_url=Count('id', filter=Q(endpoint=UsageEvent.ENDPOINT_ANALYZE_URL)),
                analyze_image=Count('id', filter=Q(endpoint=UsageEvent.ENDPOINT_ANALYZE_IMAGE)),
                analyze_video=Count('id', filter=Q(endpoint=UsageEvent.ENDPOINT_ANALYZE_VIDEO)),
                followup=Count('id', filter=Q(endpoint=UsageEvent.ENDPOINT_FOLLOWUP)),
            )
            .order_by('-requests')
        )
        for row in user_rows:
            users.append({
                'kind': 'user',
                'user_id': str(row['user_id']),
                'guest_id': None,
                'email': row['email'] or '',
                'label': row['email'] or str(row['user_id']),
                'requests': row['requests'],
                'analyze': row['analyze'],
                'analyze_url': row['analyze_url'],
                'analyze_image': row['analyze_image'],
                'analyze_video': row['analyze_video'],
                'followup': row['followup'],
                'estimated_cost_usd': str(row['estimated_cost_usd'] or Decimal('0')),
                'last_active_at': row['last_active_at'].isoformat().replace('+00:00', 'Z')
                if row['last_active_at'] else None,
                'paused': str(row['user_id']) in paused_users,
            })

        guests = []
        guest_rows = (
            counted.filter(guest_id__isnull=False, user_id__isnull=True)
            .values('guest_id')
            .annotate(
                requests=Count('id'),
                estimated_cost_usd=Coalesce(Sum('estimated_cost_usd'), Decimal('0')),
                last_active_at=Max('created_at'),
                analyze=Count('id', filter=Q(endpoint=UsageEvent.ENDPOINT_ANALYZE)),
                analyze_url=Count('id', filter=Q(endpoint=UsageEvent.ENDPOINT_ANALYZE_URL)),
                analyze_image=Count('id', filter=Q(endpoint=UsageEvent.ENDPOINT_ANALYZE_IMAGE)),
                analyze_video=Count('id', filter=Q(endpoint=UsageEvent.ENDPOINT_ANALYZE_VIDEO)),
            )
            .order_by('-requests')
        )
        for row in guest_rows:
            gid = str(row['guest_id'])
            guests.append({
                'kind': 'guest',
                'user_id': None,
                'guest_id': gid,
                'email': '',
                'label': f'guest:{gid[:8]}…',
                'requests': row['requests'],
                'analyze': row['analyze'],
                'analyze_url': row['analyze_url'],
                'analyze_image': row['analyze_image'],
                'analyze_video': row['analyze_video'],
                'followup': 0,
                'estimated_cost_usd': str(row['estimated_cost_usd'] or Decimal('0')),
                'last_active_at': row['last_active_at'].isoformat().replace('+00:00', 'Z')
                if row['last_active_at'] else None,
                'paused': gid in paused_guests,
            })

        return Response({
            'window': {
                'from': request.query_params.get('from'),
                'to': request.query_params.get('to'),
            },
            'totals': totals,
            'users': users,
            'guests': guests,
        })


class AdminUsageEventsView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        qs = _filtered_events(request)
        user_id = request.query_params.get('user_id')
        guest_id = request.query_params.get('guest_id')
        if user_id:
            try:
                qs = qs.filter(user_id=UUID(user_id))
            except (ValueError, TypeError):
                return Response({'error': 'Invalid user_id.'}, status=status.HTTP_400_BAD_REQUEST)
        if guest_id:
            try:
                qs = qs.filter(guest_id=UUID(guest_id))
            except (ValueError, TypeError):
                return Response({'error': 'Invalid guest_id.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            page = max(1, int(request.query_params.get('page', '1')))
        except ValueError:
            page = 1
        page_size = 50
        offset = (page - 1) * page_size
        total = qs.count()
        rows = qs.order_by('-created_at')[offset:offset + page_size]
        events = []
        for e in rows:
            events.append({
                'id': str(e.id),
                'user_id': str(e.user_id) if e.user_id else None,
                'guest_id': str(e.guest_id) if e.guest_id else None,
                'email': e.email,
                'endpoint': e.endpoint,
                'status': e.status,
                'agents_invoked': e.agents_invoked,
                'input_chars': e.input_chars,
                'tokens_input': e.tokens_input,
                'tokens_output': e.tokens_output,
                'estimated_cost_usd': str(e.estimated_cost_usd) if e.estimated_cost_usd is not None else None,
                'created_at': e.created_at.isoformat().replace('+00:00', 'Z'),
            })
        return Response({
            'page': page,
            'page_size': page_size,
            'total': total,
            'events': events,
        })


class AdminAccountHoldView(APIView):
    """Pause or resume one signed-in user or one guest."""

    permission_classes = [IsAdmin]

    def post(self, request):
        action = str(request.data.get('action') or '').strip().lower()
        user_raw = request.data.get('user_id') or None
        guest_raw = request.data.get('guest_id') or None
        if bool(user_raw) == bool(guest_raw):
            return Response(
                {'error': 'Provide a user_id or a guest_id.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            user_id = UUID(str(user_raw)) if user_raw else None
            guest_id = UUID(str(guest_raw)) if guest_raw else None
        except (ValueError, TypeError):
            return Response({'error': 'Invalid id.'}, status=status.HTTP_400_BAD_REQUEST)

        if action == 'pause':
            hold = pause_subject(user_id=user_id, guest_id=guest_id, automatic=False)
            return Response({
                'paused': True,
                'automatic': hold.automatic,
                'user_id': str(user_id) if user_id else None,
                'guest_id': str(guest_id) if guest_id else None,
            })
        if action == 'resume':
            resume_subject(user_id=user_id, guest_id=guest_id)
            return Response({
                'paused': False,
                'user_id': str(user_id) if user_id else None,
                'guest_id': str(guest_id) if guest_id else None,
            })
        return Response(
            {'error': 'Action must be pause or resume.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
