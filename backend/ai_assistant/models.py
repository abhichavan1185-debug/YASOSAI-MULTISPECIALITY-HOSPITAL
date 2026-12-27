from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class Conversation(TimeStampedModel):
    LANGUAGES = [("en", "English"), ("hi", "Hindi"), ("mr", "Marathi"), ("te", "Telugu")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_conversations")
    title = models.CharField(max_length=160, default="New conversation")
    language = models.CharField(max_length=10, choices=LANGUAGES, default="en")

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title


class Message(TimeStampedModel):
    ROLES = [("user", "User"), ("assistant", "Assistant"), ("tool", "Tool"), ("system", "System")]
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=ROLES)
    content = models.TextField(blank=True)
    tool_name = models.CharField(max_length=80, blank=True)
    tool_payload = models.JSONField(default=dict, blank=True)
    is_ai_generated = models.BooleanField(default=False)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.role}: {self.content[:40]}"


class AIAuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="ai_audit_entries")
    conversation = models.ForeignKey(Conversation, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_entries")
    event = models.CharField(max_length=30)  # tool_call, tool_denied, llm_request, confirmation, error
    tool_name = models.CharField(max_length=80, blank=True)
    arguments = models.JSONField(default=dict, blank=True)
    allowed = models.BooleanField(default=True)
    result_summary = models.CharField(max_length=300, blank=True)
    provider = models.CharField(max_length=60, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.event} {self.tool_name}"


class KnowledgeDocument(TimeStampedModel):
    CATEGORIES = [("policy", "Hospital policy"), ("sop", "SOP / protocol"), ("faq", "FAQ"), ("medical", "Medical reference"), ("other", "Other")]
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=10, choices=CATEGORIES, default="policy")
    content = models.TextField()
    source_name = models.CharField(max_length=200, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class KnowledgeChunk(models.Model):
    document = models.ForeignKey(KnowledgeDocument, on_delete=models.CASCADE, related_name="chunks")
    chunk_index = models.PositiveIntegerField()
    content = models.TextField()
    embedding = models.JSONField(default=list)  # portable; swap for pgvector when available
    embedding_model = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ["document", "chunk_index"]
        constraints = [models.UniqueConstraint(fields=["document", "chunk_index"], name="uniq_chunk_index")]

    def __str__(self):
        return f"{self.document.title} #{self.chunk_index}"


class PendingAction(TimeStampedModel):
    STATUS = [("pending", "Awaiting confirmation"), ("confirmed", "Confirmed and executed"), ("rejected", "Rejected"), ("failed", "Failed")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_pending_actions")
    conversation = models.ForeignKey(Conversation, null=True, blank=True, on_delete=models.SET_NULL, related_name="pending_actions")
    action_type = models.CharField(max_length=60)
    summary = models.CharField(max_length=300)
    payload = models.JSONField(default=dict)
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    result = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.action_type} ({self.status})"
