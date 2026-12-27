from rest_framework import serializers

from core.serializers import BaseModelSerializer

from . import models


class NursingAssignmentSerializer(BaseModelSerializer):
    class Meta:
        model = models.NursingAssignment
        fields = "__all__"
        read_only_fields = []


class PatientVitalsSerializer(BaseModelSerializer):
    class Meta:
        model = models.PatientVitals
        fields = "__all__"
        read_only_fields = ['recorded_by']


class MedicationAdministrationSerializer(BaseModelSerializer):
    class Meta:
        model = models.MedicationAdministration
        fields = "__all__"
        read_only_fields = ['administered_by']


class NursingNoteSerializer(BaseModelSerializer):
    class Meta:
        model = models.NursingNote
        fields = "__all__"
        read_only_fields = ['written_by']


class CarePlanSerializer(BaseModelSerializer):
    class Meta:
        model = models.CarePlan
        fields = "__all__"
        read_only_fields = ['created_by']
