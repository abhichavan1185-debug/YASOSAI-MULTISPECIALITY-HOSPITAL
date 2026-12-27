from rest_framework import serializers

from core.serializers import BaseModelSerializer

from . import models


class EmployeeProfileSerializer(BaseModelSerializer):
    class Meta:
        model = models.EmployeeProfile
        fields = "__all__"
        read_only_fields = []


class ShiftSerializer(BaseModelSerializer):
    class Meta:
        model = models.Shift
        fields = "__all__"
        read_only_fields = []


class ShiftAssignmentSerializer(BaseModelSerializer):
    class Meta:
        model = models.ShiftAssignment
        fields = "__all__"
        read_only_fields = []


class AttendanceSerializer(BaseModelSerializer):
    class Meta:
        model = models.Attendance
        fields = "__all__"
        read_only_fields = []


class LeaveRequestSerializer(BaseModelSerializer):
    class Meta:
        model = models.LeaveRequest
        fields = "__all__"
        read_only_fields = ['decided_by']


class SalaryRecordSerializer(BaseModelSerializer):
    class Meta:
        model = models.SalaryRecord
        fields = "__all__"
        read_only_fields = []
