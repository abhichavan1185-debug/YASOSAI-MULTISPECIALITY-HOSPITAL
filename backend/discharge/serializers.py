from rest_framework import serializers

from core.serializers import BaseModelSerializer

from . import models


class DischargeRequestSerializer(BaseModelSerializer):
    has_summary = serializers.SerializerMethodField()
    patient_name = serializers.CharField(source="admission.patient.full_name", read_only=True)
    patient_id = serializers.CharField(source="admission.patient.patient_id", read_only=True)
    admission_no = serializers.CharField(source="admission.admission_no", read_only=True)
    bed_label = serializers.SerializerMethodField()

    class Meta:
        model = models.DischargeRequest
        fields = "__all__"
        read_only_fields = ["requested_by", "approved_by", "approved_at", "completed_at", "status"]

    def get_has_summary(self, obj):
        return hasattr(obj, "summary")

    def get_bed_label(self, obj):
        return str(obj.admission.bed) if obj.admission.bed else "Unassigned"

    def validate(self, attrs):
        attrs = super().validate(attrs)
        adm = attrs.get("admission")
        if self.instance is None and adm is not None and adm.status == "discharged":
            raise serializers.ValidationError({"admission": "This patient has already been discharged."})
        return attrs


class DischargeSummarySerializer(BaseModelSerializer):
    class Meta:
        model = models.DischargeSummary
        fields = "__all__"
        read_only_fields = ["prepared_by"]
