# analysis/conversation_views.py — History CRUD + follow-up messages (JWT required).

import logging
from uuid import UUID

from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from django.conf import settings

from .authentication import LocalDesktopAuthentication, SupabaseJWTAuthentication
from .models import AnalysisResult, Conversation, Message
from .permissions import IsSupabaseAuthenticated
from .serializers import (
    CreateConversationSerializer,
    FollowupMessageSerializer,
    RenameConversationSerializer,
)
from .services.followup import answer_followup
from .services.titles import descriptive_title
from .throttles import AnalysisAnonRateThrottle, AnalysisUserRateThrottle

logger = logging.getLogger(__name__)

HISTORY_AUTH_CLASSES = (
    [LocalDesktopAuthentication, SupabaseJWTAuthentication]
    if getattr(settings, 'DESKTOP_MODE', False)
    else [SupabaseJWTAuthentication]
)


def _user_id(request) -> UUID:
    return UUID(str(request.user.id))


def _owned_conversation(request, pk):
    try:
        conv_id = UUID(str(pk))
    except (ValueError, TypeError):
        return None
    return Conversation.objects.filter(id=conv_id, user_id=_user_id(request)).first()


def _preview(conversation: Conversation) -> str:
    first = next(
        (m for m in conversation.messages.all() if m.role == Message.ROLE_USER),
        None,
    )
    if not first:
        return ''
    text = (first.content or first.input_url or '').strip().replace('\n', ' ')
    if first.input_type == Message.INPUT_IMAGE and not text:
        return 'Photo analysis'
    return text[:120]


def _message_payload(message: Message) -> dict:
    analysis = None
    if hasattr(message, 'analysis') and message.analysis is not None:
        analysis = {
            'consensus': message.analysis.consensus,
            'individual': message.analysis.individual,
        }
    return {
        'id': str(message.id),
        'role': message.role,
        'kind': message.kind,
        'content': message.content,
        'input_type': message.input_type,
        'input_url': message.input_url,
        'image_path': message.image_path,
        'preview_paths': message.preview_paths or [],
        'created_at': message.created_at.isoformat(),
        'analysis': analysis,
    }


def _conversation_detail(conversation: Conversation) -> dict:
    messages = (
        conversation.messages.select_related('analysis').order_by('created_at')
    )
    return {
        'id': str(conversation.id),
        'title': conversation.title,
        'created_at': conversation.created_at.isoformat(),
        'updated_at': conversation.updated_at.isoformat(),
        'messages': [_message_payload(m) for m in messages],
    }


def _default_title(data: dict) -> str:
    """Name the thread from the article, headline, transcript, or verdict.

    Create always derives the title. Rename is a separate request, so a
    generic label from the client does not stick.
    """
    return descriptive_title(data) or 'New analysis'


class ConversationListCreateView(APIView):
    authentication_classes = HISTORY_AUTH_CLASSES
    permission_classes = [IsSupabaseAuthenticated]

    def get(self, request):
        convos = (
            Conversation.objects.filter(user_id=_user_id(request))
            .prefetch_related('messages')
        )
        payload = [
            {
                'id': str(c.id),
                'title': c.title,
                'updated_at': c.updated_at.isoformat(),
                'created_at': c.created_at.isoformat(),
                'preview': _preview(c),
            }
            for c in convos
        ]
        return Response(payload)

    def post(self, request):
        serializer = CreateConversationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        data = serializer.validated_data
        user_id = _user_id(request)

        with transaction.atomic():
            conversation = Conversation.objects.create(
                user_id=user_id,
                title=_default_title(data),
            )
            user_msg = Message.objects.create(
                conversation=conversation,
                role=Message.ROLE_USER,
                kind=Message.KIND_ANALYSIS,
                content=data.get('content') or '',
                input_type=data['input_type'],
                input_url=data.get('input_url') or '',
                image_path=data.get('image_path') or '',
                preview_paths=data.get('preview_paths') or [],
            )
            assistant_msg = Message.objects.create(
                conversation=conversation,
                role=Message.ROLE_ASSISTANT,
                kind=Message.KIND_ANALYSIS,
                content='',
                input_type=data['input_type'],
            )
            AnalysisResult.objects.create(
                message=assistant_msg,
                consensus=data['consensus'],
                individual=data['individual'],
            )

        logger.info('Saved conversation %s user message %s', conversation.id, user_msg.id)
        conversation.refresh_from_db()
        return Response(_conversation_detail(conversation), status=status.HTTP_201_CREATED)


class ConversationDetailView(APIView):
    authentication_classes = HISTORY_AUTH_CLASSES
    permission_classes = [IsSupabaseAuthenticated]

    def get(self, request, pk):
        conversation = _owned_conversation(request, pk)
        if not conversation:
            return Response({'error': 'Conversation not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(_conversation_detail(conversation))

    def patch(self, request, pk):
        conversation = _owned_conversation(request, pk)
        if not conversation:
            return Response({'error': 'Conversation not found.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = RenameConversationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        conversation.title = serializer.validated_data['title']
        conversation.save(update_fields=['title', 'updated_at'])
        return Response({
            'id': str(conversation.id),
            'title': conversation.title,
            'updated_at': conversation.updated_at.isoformat(),
        })

    def delete(self, request, pk):
        conversation = _owned_conversation(request, pk)
        if not conversation:
            return Response({'error': 'Conversation not found.'}, status=status.HTTP_404_NOT_FOUND)
        conversation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ConversationFollowupView(APIView):
    authentication_classes = HISTORY_AUTH_CLASSES
    permission_classes = [IsSupabaseAuthenticated]
    throttle_classes = [AnalysisUserRateThrottle, AnalysisAnonRateThrottle]

    def post(self, request, pk):
        conversation = _owned_conversation(request, pk)
        if not conversation:
            return Response({'error': 'Conversation not found.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = FollowupMessageSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        question = serializer.validated_data['content']

        analysis_msg = (
            conversation.messages.filter(
                role=Message.ROLE_ASSISTANT,
                kind=Message.KIND_ANALYSIS,
            )
            .select_related('analysis')
            .order_by('created_at')
            .first()
        )
        if not analysis_msg or not hasattr(analysis_msg, 'analysis'):
            return Response(
                {'error': 'This thread has no analysis to follow up on.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        prior = [
            {'role': m.role, 'content': m.content}
            for m in conversation.messages.filter(kind=Message.KIND_FOLLOWUP).order_by('created_at')
        ]

        try:
            answer = answer_followup(question, analysis_msg.analysis.consensus, prior)
        except Exception as exc:
            logger.exception('Follow-up failed: %s', exc)
            return Response(
                {'error': 'Could not answer that follow-up. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        with transaction.atomic():
            user_msg = Message.objects.create(
                conversation=conversation,
                role=Message.ROLE_USER,
                kind=Message.KIND_FOLLOWUP,
                content=question,
                input_type=Message.INPUT_FOLLOWUP,
            )
            assistant_msg = Message.objects.create(
                conversation=conversation,
                role=Message.ROLE_ASSISTANT,
                kind=Message.KIND_FOLLOWUP,
                content=answer,
                input_type=Message.INPUT_FOLLOWUP,
            )
            conversation.updated_at = timezone.now()
            conversation.save(update_fields=['updated_at'])

        return Response(
            {
                'user': _message_payload(user_msg),
                'assistant': _message_payload(assistant_msg),
            },
            status=status.HTTP_201_CREATED,
        )
