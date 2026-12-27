from django.urls import path

from core.registry import ResourceRegistry

from . import views

app_name = "ai_assistant"

ResourceRegistry.register("ai_assistant", "knowledge-documents", views.KnowledgeDocumentCollectionAPIView)
ResourceRegistry.register("ai_assistant", "audit-logs", views.AIAuditLogCollectionAPIView)

urlpatterns = [
    path("status/", views.AIStatusAPIView.as_view(), name="status"),
    path("chat/", views.ChatAPIView.as_view(), name="chat"),
    path("conversations/", views.ConversationCollectionAPIView.as_view(), name="conversations"),
    path("conversations/<int:pk>/", views.ConversationDetailAPIView.as_view(), name="conversation-detail"),
    path("actions/<int:pk>/confirm/", views.PendingActionConfirmAPIView.as_view(), name="action-confirm"),
    path("actions/<int:pk>/reject/", views.PendingActionRejectAPIView.as_view(), name="action-reject"),
    path("knowledge-documents/", views.KnowledgeDocumentCollectionAPIView.as_view(), name="knowledge-documents"),
    path("knowledge-documents/upload/", views.KnowledgeUploadAPIView.as_view(), name="knowledge-upload"),
    path("knowledge-documents/<int:pk>/", views.KnowledgeDocumentDetailAPIView.as_view(), name="knowledge-document-detail"),
    path("knowledge/reindex/", views.KnowledgeReindexAPIView.as_view(), name="reindex"),
    path("audit-logs/", views.AIAuditLogCollectionAPIView.as_view(), name="audit-logs"),
]
