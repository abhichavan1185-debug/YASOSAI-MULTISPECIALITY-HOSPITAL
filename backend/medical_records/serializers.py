from rest_framework import serializers

from core.serializers import BaseModelSerializer

from . import models


class MedicalRecordSerializer(BaseModelSerializer):
    class Meta:
        model = models.MedicalRecord
        fields = "__all__"
        read_only_fields = ['created_by']


class TreatmentHistorySerializer(BaseModelSerializer):
    class Meta:
        model = models.TreatmentHistory
        fields = "__all__"
        read_only_fields = []
