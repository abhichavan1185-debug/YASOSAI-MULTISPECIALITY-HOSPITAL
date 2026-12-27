from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .services import OPDService
from . import models


class OPDVisitSerializer(BaseModelSerializer):
    class Meta:
        model = models.OPDVisit
        fields = "__all__"
        read_only_fields = ['created_by', 'started_at', 'completed_at', 'token_number']

    def validate(self, attrs):
        attrs = super().validate(attrs)
        OPDService.validate(attrs, self.instance)
        return attrs


class OPDVitalsSerializer(BaseModelSerializer):
    class Meta:
        model = models.OPDVitals
        fields = "__all__"
        read_only_fields = ['recorded_by']


class ConsultationSerializer(BaseModelSerializer):
    class Meta:
        model = models.Consultation
        fields = "__all__"
        read_only_fields = ['created_by']


class InvestigationRequestSerializer(BaseModelSerializer):
    class Meta:
        model = models.InvestigationRequest
        fields = "__all__"
        read_only_fields = ['created_by']
