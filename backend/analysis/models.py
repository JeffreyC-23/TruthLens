# analysis/models.py — Persistent chat/analysis history.
# Identity lives in Supabase Auth (user_id = JWT `sub`). Django stores app data only.

import uuid

from django.db import models


class Conversation(models.Model):
    """One sidebar thread belonging to a single Supabase user."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    title = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'conversations'
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user_id', '-updated_at'], name='conv_user_updated_idx'),
        ]

    def __str__(self):
        return self.title


class Message(models.Model):
    ROLE_USER = 'user'
    ROLE_ASSISTANT = 'assistant'
    ROLE_CHOICES = [
        (ROLE_USER, 'user'),
        (ROLE_ASSISTANT, 'assistant'),
    ]

    KIND_ANALYSIS = 'analysis'
    KIND_FOLLOWUP = 'followup'
    KIND_CHOICES = [
        (KIND_ANALYSIS, 'analysis'),
        (KIND_FOLLOWUP, 'followup'),
    ]

    INPUT_ARTICLE = 'article'
    INPUT_URL = 'url'
    INPUT_IMAGE = 'image'
    INPUT_VIDEO = 'video'
    INPUT_FOLLOWUP = 'followup'
    INPUT_CHOICES = [
        (INPUT_ARTICLE, 'article'),
        (INPUT_URL, 'url'),
        (INPUT_IMAGE, 'image'),
        (INPUT_VIDEO, 'video'),
        (INPUT_FOLLOWUP, 'followup'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        Conversation,
        related_name='messages',
        on_delete=models.CASCADE,
        db_column='conversation_id',
    )
    role = models.CharField(max_length=16, choices=ROLE_CHOICES)
    kind = models.CharField(max_length=16, choices=KIND_CHOICES)
    content = models.TextField(blank=True, default='')
    input_type = models.CharField(max_length=16, choices=INPUT_CHOICES, null=True, blank=True)
    input_url = models.CharField(max_length=2048, blank=True, default='')
    image_path = models.CharField(max_length=512, blank=True, default='')
    # File paths for the analyzed photo, or each sampled video frame. Not the bytes.
    preview_paths = models.JSONField(blank=True, default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'messages'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'created_at'], name='msg_conv_created_idx'),
        ]

    def __str__(self):
        return f'{self.role}:{self.kind}'


class AnalysisResult(models.Model):
    """TruthLens 3-agent payload attached to an assistant analysis message."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message = models.OneToOneField(
        Message,
        related_name='analysis',
        on_delete=models.CASCADE,
        db_column='message_id',
    )
    consensus = models.JSONField()
    individual = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'analysis_results'


class UsageEvent(models.Model):
    """Append-only meter of billable AI analyze requests (users and guests)."""

    ENDPOINT_ANALYZE = 'analyze'
    ENDPOINT_ANALYZE_URL = 'analyze_url'
    ENDPOINT_ANALYZE_IMAGE = 'analyze_image'
    ENDPOINT_ANALYZE_VIDEO = 'analyze_video'
    ENDPOINT_FOLLOWUP = 'followup'
    ENDPOINT_CHOICES = [
        (ENDPOINT_ANALYZE, 'analyze'),
        (ENDPOINT_ANALYZE_URL, 'analyze_url'),
        (ENDPOINT_ANALYZE_IMAGE, 'analyze_image'),
        (ENDPOINT_ANALYZE_VIDEO, 'analyze_video'),
        (ENDPOINT_FOLLOWUP, 'followup'),
    ]

    STATUS_SUCCESS = 'success'
    STATUS_ERROR = 'error'
    STATUS_LIMITED = 'limited'
    STATUS_CHOICES = [
        (STATUS_SUCCESS, 'success'),
        (STATUS_ERROR, 'error'),
        (STATUS_LIMITED, 'limited'),
    ]

    TIER_FULL = 'full'
    TIER_FREE = 'free'
    TIER_CHOICES = [
        (TIER_FULL, 'full'),
        (TIER_FREE, 'free'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(null=True, blank=True, db_index=True)
    guest_id = models.UUIDField(null=True, blank=True, db_index=True)
    email = models.EmailField(blank=True, default='')
    ip_hash = models.CharField(max_length=64, blank=True, default='', db_index=True)
    endpoint = models.CharField(max_length=32, choices=ENDPOINT_CHOICES)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES)
    tier = models.CharField(max_length=16, choices=TIER_CHOICES, default=TIER_FULL)
    agents_invoked = models.PositiveSmallIntegerField(default=0)
    input_chars = models.PositiveIntegerField(default=0)
    tokens_input = models.PositiveIntegerField(null=True, blank=True)
    tokens_output = models.PositiveIntegerField(null=True, blank=True)
    estimated_cost_usd = models.DecimalField(
        max_digits=10, decimal_places=6, null=True, blank=True
    )
    provider_breakdown = models.JSONField(default=dict, blank=True)
    request_id = models.UUIDField(default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'usage_events'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user_id', '-created_at'], name='usage_user_created_idx'),
            models.Index(fields=['guest_id', '-created_at'], name='usage_guest_created_idx'),
            models.Index(fields=['-created_at'], name='usage_created_idx'),
        ]

    def __str__(self):
        who = self.email or self.user_id or self.guest_id or 'anon'
        return f'{self.endpoint}:{self.status}:{who}'


class AccountHold(models.Model):
    """Pause a signed-in user or a guest until an admin resumes them.

    A paused row blocks analysis. Resume keeps the row as active and records
    when the pause was cleared, so the same burst does not immediately pause
    them again. The next burst starts from that time.
    """

    STATUS_PAUSED = 'paused'
    STATUS_ACTIVE = 'active'
    STATUS_CHOICES = [
        (STATUS_PAUSED, 'paused'),
        (STATUS_ACTIVE, 'active'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(null=True, blank=True)
    guest_id = models.UUIDField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PAUSED)
    automatic = models.BooleanField(default=False)
    released_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'account_holds'
        constraints = [
            models.UniqueConstraint(
                fields=['user_id'],
                condition=models.Q(user_id__isnull=False),
                name='account_hold_user_unique',
            ),
            models.UniqueConstraint(
                fields=['guest_id'],
                condition=models.Q(guest_id__isnull=False),
                name='account_hold_guest_unique',
            ),
            models.CheckConstraint(
                check=models.Q(user_id__isnull=False) | models.Q(guest_id__isnull=False),
                name='account_hold_has_subject',
            ),
        ]

    def __str__(self):
        who = self.user_id or self.guest_id
        return f'{self.status}:{who}'
