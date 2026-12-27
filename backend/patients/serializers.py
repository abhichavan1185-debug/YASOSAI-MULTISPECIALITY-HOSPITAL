from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .rules import PatientRules
from . import models


class PatientSerializer(BaseModelSerializer):
    class Meta:
        model = models.Patient
        fields = "__all__"
        read_only_fields = ['registered_by']

    def validate(self, attrs):
        attrs = super().validate(attrs)
        PatientRules.validate(attrs, self.instance)
        return attrs


class AllergySerializer(BaseModelSerializer):
    class Meta:
        model = models.Allergy
        fields = "__all__"
        read_only_fields = []


class EmergencyContactSerializer(BaseModelSerializer):
    class Meta:
        model = models.EmergencyContact
        fields = "__all__"
        read_only_fields = []


class MedicalHistoryEntrySerializer(BaseModelSerializer):
    class Meta:
        model = models.MedicalHistoryEntry
        fields = "__all__"
        read_only_fields = []


class PatientDocumentSerializer(BaseModelSerializer):
    class Meta:
        model = models.PatientDocument
        fields = "__all__"
        read_only_fields = ['uploaded_by']
