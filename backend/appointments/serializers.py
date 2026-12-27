from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .services import AppointmentService
from . import models


class AppointmentSerializer(BaseModelSerializer):
    class Meta:
        model = models.Appointment
        fields = "__all__"
        read_only_fields = ['created_by', 'token_number', 'rescheduled_from']

    def validate(self, attrs):
        attrs = super().validate(attrs)
        AppointmentService.validate(attrs, self.instance, self.context['request'].user)
        return attrs
