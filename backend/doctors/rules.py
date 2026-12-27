from rest_framework import serializers

from accounts.roles import Role


class DoctorRules:
    @staticmethod
    def validate(attrs, instance=None):
        user = attrs.get("user")
        if user and user.role != Role.DOCTOR:
            raise serializers.ValidationError({"user": "Linked user must have the Doctor role."})
        for field in ("consultation_fee", "follow_up_fee"):
            if attrs.get(field) is not None and attrs[field] < 0:
                raise serializers.ValidationError({field: "Fee cannot be negative."})

    @staticmethod
    def validate_schedule(attrs, instance=None):
        from .models import DoctorSchedule

        doctor = attrs.get("doctor") or (instance.doctor if instance else None)
        weekday = attrs.get("weekday", instance.weekday if instance else None)
        start = attrs.get("start_time") or (instance.start_time if instance else None)
        end = attrs.get("end_time") or (instance.end_time if instance else None)
        if start and end and end <= start:
            raise serializers.ValidationError({"end_time": "End time must be after start time."})
        if attrs.get("slot_minutes") is not None and attrs["slot_minutes"] < 5:
            raise serializers.ValidationError({"slot_minutes": "Slot length must be at least 5 minutes."})
        qs = DoctorSchedule.objects.filter(doctor=doctor, weekday=weekday, is_active=True, start_time__lt=end, end_time__gt=start)
        if instance:
            qs = qs.exclude(pk=instance.pk)
        if qs.exists():
            raise serializers.ValidationError("This schedule overlaps an existing schedule for the same day.")

    @staticmethod
    def validate_leave(attrs, instance=None):
        start = attrs.get("start_date") or (instance.start_date if instance else None)
        end = attrs.get("end_date") or (instance.end_date if instance else None)
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": "End date cannot be before start date."})
