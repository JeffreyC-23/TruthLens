# analysis/admin_views.py — Admin-only usage metering APIs.

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from django.db.models import Count, Max, Q, Sum
from django.db.models.functions import Coalesce
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import UsageEvent
from .permissions import IsAdmin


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
