from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .services import SurgeryService
from . import models


class OTRoomSerializer(BaseModelSerializer):
    class Meta:
        model = models.OTRoom
        fields = "__all__"
        read_only_fields = []


class SurgerySerializer(BaseModelSerializer):
    class Meta:
        model = models.Surgery
        fields = "__all__"
        read_only_fields = ['created_by', 'status', 'actual_start', 'actual_end']

    def validate(self, attrs):
        attrs = super().validate(attrs)
        SurgeryService.validate(attrs, self.instance)
        return attrs


class PreOpChecklistSerializer(BaseModelSerializer):
    class Meta:
        model = models.PreOpChecklist
        fields = "__all__"
        read_only_fields = []


class PostOpNoteSerializer(BaseModelSerializer):
    class Meta:
        model = models.PostOpNote
        fields = "__all__"
        read_only_fields = ['written_by']
