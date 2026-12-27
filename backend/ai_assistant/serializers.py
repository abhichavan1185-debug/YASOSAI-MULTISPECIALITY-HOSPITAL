from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .models import AIAuditLog, Conversation, KnowledgeChunk, KnowledgeDocument, Message, PendingAction


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "tool_name", "tool_payload", "is_ai_generated", "created_at"]


class ConversationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Conversation
        fields = ["id", "title", "language", "created_at", "updated_at"]


class PendingActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PendingAction
        fields = ["id", "action_type", "summary", "payload", "status", "result", "created_at"]


class AIAuditLogSerializer(BaseModelSerializer):
    class Meta:
        model = AIAuditLog
        fields = "__all__"


class KnowledgeDocumentSerializer(BaseModelSerializer):
    chunks_count = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = KnowledgeDocument
        fields = "__all__"
        read_only_fields = ["uploaded_by"]

    def get_chunks_count(self, obj):
        if hasattr(obj, "_chunks_count"):
            return obj._chunks_count
        return obj.chunks.count()

    def validate_title(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("Title cannot be blank.")
        return cleaned

    def validate_content(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("Document content cannot be blank.")
        return cleaned


class KnowledgeChunkSerializer(BaseModelSerializer):
    class Meta:
        model = KnowledgeChunk
        exclude = ["embedding"]
