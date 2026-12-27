from django.contrib import admin

from . import models


class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "title", "updated_at")
    search_fields = ("title", "user__username")


class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "conversation", "role", "tool_name", "is_ai_generated", "created_at")
    list_filter = ("role",)


class AIAuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "event", "tool_name", "allowed", "provider")
    list_filter = ("event", "allowed")
    readonly_fields = [f.name for f in models.AIAuditLog._meta.fields]


class KnowledgeDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "is_active", "updated_at")
    search_fields = ("title", "content")


class KnowledgeChunkAdmin(admin.ModelAdmin):
    list_display = ("document", "chunk_index", "embedding_model")


class PendingActionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "action_type", "status", "created_at")
    list_filter = ("status",)


admin.site.register(models.Conversation, ConversationAdmin)
admin.site.register(models.Message, MessageAdmin)
admin.site.register(models.AIAuditLog, AIAuditLogAdmin)
admin.site.register(models.KnowledgeDocument, KnowledgeDocumentAdmin)
admin.site.register(models.KnowledgeChunk, KnowledgeChunkAdmin)
admin.site.register(models.PendingAction, PendingActionAdmin)
