from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .rules import DoctorRules
from . import models


class DoctorSerializer(BaseModelSerializer):
    class Meta:
        model = models.Doctor
        fields = "__all__"
        read_only_fields = []

    def validate(self, attrs):
        attrs = super().validate(attrs)
        DoctorRules.validate(attrs, self.instance)
        return attrs


class DoctorScheduleSerializer(BaseModelSerializer):
    class Meta:
        model = models.DoctorSchedule
        fields = "__all__"
        read_only_fields = []

    def validate(self, attrs):
        attrs = super().validate(attrs)
        DoctorRules.validate_schedule(attrs, self.instance)
        return attrs


class DoctorLeaveSerializer(BaseModelSerializer):
    class Meta:
        model = models.DoctorLeave
        fields = "__all__"
        read_only_fields = ['approved_by']

    def validate(self, attrs):
        attrs = super().validate(attrs)
        DoctorRules.validate_leave(attrs, self.instance)
        return attrs
