from django.db.models import Count
from django.http import Http404
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .agent import LANGUAGE_NAMES, AgentService, ConfirmationService
from .llm import ProviderFactory
from .models import AIAuditLog, Conversation, KnowledgeChunk, KnowledgeDocument, PendingAction
from .rag import KnowledgeService, extract_text_from_file
from .serializers import (AIAuditLogSerializer, ConversationSerializer, KnowledgeChunkSerializer, KnowledgeDocumentSerializer,
                          MessageSerializer, PendingActionSerializer)
from .tools import ToolRegistry


class AIBase(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "ai"

    def conversation(self, request, pk):
        try:
            return Conversation.objects.get(pk=pk, user=request.user)
        except Conversation.DoesNotExist:
            raise Http404


class AIStatusAPIView(AIBase):
    def get(self, request):
        provider = ProviderFactory.get()
        return Response({
            "provider": provider.name,
            "external_llm": provider.name != "rule-based-fallback",
            "voice_enabled": True,
            "supported_languages": [{"code": k, "label": v} for k, v in LANGUAGE_NAMES.items()],
            "tools": [t["function"]["name"] for t in ToolRegistry.specs_for(request.user)],
            "notice": "Replies are AI-generated from live hospital data & medical knowledge. Verify before acting. Not a substitute for a doctor. Emergency: dial 112.",
        })


class ConversationCollectionAPIView(AIBase):
    def get(self, request):
        return Response(ConversationSerializer(Conversation.objects.filter(user=request.user)[:50], many=True).data)

    def post(self, request):
        c = Conversation.objects.create(user=request.user)
        return Response(ConversationSerializer(c).data, status=201)


class ConversationDetailAPIView(AIBase):
    def get(self, request, pk):
        c = self.conversation(request, pk)
        msgs = c.messages.exclude(role="tool")
        return Response({"conversation": ConversationSerializer(c).data, "messages": MessageSerializer(msgs, many=True).data,
                         "pending_actions": PendingActionSerializer(c.pending_actions.filter(status="pending"), many=True).data})

    def delete(self, request, pk):
        self.conversation(request, pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChatAPIView(AIBase):
    def post(self, request):
        text = str(request.data.get("content", "")).strip()
        if not text:
            raise serializers.ValidationError({"content": "Message cannot be empty."})
        if len(text) > 2000:
            raise serializers.ValidationError({"content": "Message is too long (max 2000 characters)."})
        lang = request.data.get("language")
        context = request.data.get("context") if isinstance(request.data.get("context"), dict) else None
        conv = self.conversation(request, request.data["conversation"]) if request.data.get("conversation") else Conversation.objects.create(user=request.user, language=lang if lang in LANGUAGE_NAMES else "en")
        reply, pending, provider = AgentService.respond(request.user, conv, text, language=lang, context=context)
        return Response({"conversation": conv.pk, "title": conv.title, "language": conv.language, "provider": provider, "reply": MessageSerializer(reply).data,
                         "pending_actions": PendingActionSerializer(pending, many=True).data})


class PendingActionAPIView(AIBase):
    def get_action(self, request, pk):
        try:
            return PendingAction.objects.get(pk=pk, user=request.user)
        except PendingAction.DoesNotExist:
            raise Http404


class PendingActionConfirmAPIView(PendingActionAPIView):
    def post(self, request, pk):
        return Response(PendingActionSerializer(ConfirmationService.confirm(self.get_action(request, pk), request.user)).data)


class PendingActionRejectAPIView(PendingActionAPIView):
    def post(self, request, pk):
        return Response(PendingActionSerializer(ConfirmationService.reject(self.get_action(request, pk), request.user)).data)


class AIAuditLogCollectionAPIView(ModelCollectionAPIView):
    model = AIAuditLog
    serializer_class = AIAuditLogSerializer
    read_roles = Role.ADMINS
    write_roles = ()
    http_method_names = ["get", "head", "options"]


class KnowledgeDocumentCollectionAPIView(ModelCollectionAPIView):
    model = KnowledgeDocument
    serializer_class = KnowledgeDocumentSerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS
    delete_roles = Role.ADMINS

    @classmethod
    def search_fields(cls):
        return ["title", "content", "source_name"]

    def scoped_queryset(self, request):
        return super().scoped_queryset(request).annotate(_chunks_count=Count("chunks"))

    def perform_create(self, serializer):
        doc = serializer.save(uploaded_by=self.request.user)
        doc._chunks_count = KnowledgeService.index(doc)
        return doc


class KnowledgeDocumentDetailAPIView(ModelDetailAPIView):
    model = KnowledgeDocument
    serializer_class = KnowledgeDocumentSerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS
    delete_roles = Role.ADMINS

    def scoped_queryset(self, request):
        return super().scoped_queryset(request).annotate(_chunks_count=Count("chunks"))

    def perform_update(self, serializer):
        doc = serializer.save()
        doc._chunks_count = KnowledgeService.index(doc)
        return doc


class KnowledgeReindexAPIView(AIBase):
    def post(self, request):
        if request.user.role not in Role.ADMINS:
            return Response({"detail": "Your role is not permitted to perform this action."}, status=403)
        return Response({"chunks_indexed": KnowledgeService.reindex_all()})


class KnowledgeUploadAPIView(AIBase):
    def post(self, request):
        if request.user.role not in Role.ADMINS:
            return Response({"detail": "Your role is not permitted to upload knowledge documents."}, status=403)
        f = request.FILES.get("file")
        if not f:
            raise serializers.ValidationError({"file": "Please upload a .txt, .md, .csv, or .pdf file."})
        extracted = extract_text_from_file(f).strip()
        if not extracted:
            raise serializers.ValidationError({"file": "Could not extract readable text from this file."})
        title = str(request.data.get("title") or f.name)[:200]
        category = request.data.get("category", "medical")
        if category not in dict(KnowledgeDocument.CATEGORIES):
            category = "other"
        doc = KnowledgeDocument.objects.create(
            title=title,
            category=category,
            content=extracted[:200000],
            source_name=f.name[:200],
            uploaded_by=request.user,
        )
        chunks = KnowledgeService.index(doc)
        return Response({"document": KnowledgeDocumentSerializer(doc).data, "chunks_indexed": chunks}, status=201)
