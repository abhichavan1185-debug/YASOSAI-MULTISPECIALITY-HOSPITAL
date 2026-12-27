from rest_framework import serializers

from core.serializers import BaseModelSerializer

from . import models


class WardSerializer(BaseModelSerializer):
    bed_count = serializers.IntegerField(source="beds.count", read_only=True)

    class Meta:
        model = models.Ward
        fields = "__all__"
        read_only_fields = []


class BedSerializer(BaseModelSerializer):
    class Meta:
        model = models.Bed
        fields = "__all__"
        read_only_fields = []

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if self.instance is not None and "status" in attrs and attrs["status"] != self.instance.status:
            from admissions.models import Admission
            has_open = Admission.objects.filter(bed=self.instance).exclude(status="discharged").exists()
            if has_open:
                raise serializers.ValidationError({"status": "Occupied bed status cannot be changed directly while an admission is active."})
            if self.instance.status == "maintenance" and attrs["status"] == "available":
                raise serializers.ValidationError({"status": "Use the complete-maintenance action to reopen a maintenance bed."})
        return attrs


class BedMaintenanceLogSerializer(BaseModelSerializer):
    class Meta:
        model = models.BedMaintenanceLog
        fields = "__all__"
        read_only_fields = ["reported_by", "completed_by", "completed_at"]
