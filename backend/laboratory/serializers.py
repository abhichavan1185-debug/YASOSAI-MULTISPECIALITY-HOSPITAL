from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .services import LabService
from . import models


class LabTestSerializer(BaseModelSerializer):
    class Meta:
        model = models.LabTest
        fields = "__all__"
        read_only_fields = []


class LabTestParameterSerializer(BaseModelSerializer):
    class Meta:
        model = models.LabTestParameter
        fields = "__all__"
        read_only_fields = []


class LabOrderSerializer(BaseModelSerializer):
    class Meta:
        model = models.LabOrder
        fields = "__all__"
        read_only_fields = ['created_by', 'status']


class LabOrderItemSerializer(BaseModelSerializer):
    class Meta:
        model = models.LabOrderItem
        fields = "__all__"
        read_only_fields = []


class LabSampleSerializer(BaseModelSerializer):
    class Meta:
        model = models.LabSample
        fields = "__all__"
        read_only_fields = ['collected_by']


class LabResultSerializer(BaseModelSerializer):
    class Meta:
        model = models.LabResult
        fields = "__all__"
        read_only_fields = ['entered_by', 'verified_by', 'verified_at']

    def validate(self, attrs):
        attrs = super().validate(attrs)
        LabService.validate_result(attrs, self.instance)
        return attrs
