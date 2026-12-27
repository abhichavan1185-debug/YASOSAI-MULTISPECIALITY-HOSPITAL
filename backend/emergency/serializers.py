from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .services import EmergencyService
from . import models


class EmergencyCaseSerializer(BaseModelSerializer):
    class Meta:
        model = models.EmergencyCase
        fields = "__all__"
        read_only_fields = ['created_by', 'admission']

    def validate(self, attrs):
        attrs = super().validate(attrs)
        EmergencyService.validate(attrs, self.instance)
        return attrs


class TriageAssessmentSerializer(BaseModelSerializer):
    class Meta:
        model = models.TriageAssessment
        fields = "__all__"
        read_only_fields = ['assessed_by']


class EmergencyTreatmentSerializer(BaseModelSerializer):
    class Meta:
        model = models.EmergencyTreatment
        fields = "__all__"
        read_only_fields = ['performed_by']
