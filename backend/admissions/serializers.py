from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .services import AdmissionService
from . import models


class AdmissionSerializer(BaseModelSerializer):
    class Meta:
        model = models.Admission
        fields = "__all__"
        read_only_fields = ['admitted_by', 'discharged_at', 'status']

    def validate(self, attrs):
        attrs = super().validate(attrs)
        AdmissionService.validate(attrs, self.instance)
        return attrs


class BedHistorySerializer(BaseModelSerializer):
    class Meta:
        model = models.BedHistory
        fields = "__all__"
        read_only_fields = ['assigned_by']
