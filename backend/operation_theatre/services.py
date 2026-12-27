from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from medical_records.services import MedicalRecordService

from .models import OTRoom, Surgery

ACTIVE = ["scheduled", "pre_op", "in_progress"]


class SurgeryService:
    @staticmethod
    def _clash(field, value, start, end, instance):
        qs = Surgery.objects.filter(**{field: value}, status__in=ACTIVE, scheduled_start__lt=end, scheduled_end__gt=start)
        if instance is not None:
            qs = qs.exclude(pk=instance.pk)
        return qs.exists()

    @classmethod
    def validate(cls, attrs, instance=None):
        def pick(n):
            return attrs.get(n, getattr(instance, n, None) if instance else None)

        start, end, room = pick("scheduled_start"), pick("scheduled_end"), pick("ot_room")
        surgeon, anaes = pick("surgeon"), pick("anaesthetist")
        if start and end and end <= start:
            raise serializers.ValidationError({"scheduled_end": "End must be after start."})
        if instance is None and start and start < timezone.now():
            raise serializers.ValidationError({"scheduled_start": "Surgery cannot be scheduled in the past."})
        if surgeon and anaes and surgeon.pk == anaes.pk:
            raise serializers.ValidationError({"anaesthetist": "Surgeon and anaesthetist must be different doctors."})
        if not (start and end):
            return
        if room and room.status == "maintenance":
            raise serializers.ValidationError({"ot_room": "This OT room is under maintenance."})
        if room and cls._clash("ot_room", room, start, end, instance):
            raise serializers.ValidationError({"ot_room": "OT room is already booked for an overlapping time."})
        if surgeon and cls._clash("surgeon", surgeon, start, end, instance):
            raise serializers.ValidationError({"surgeon": "Surgeon is already scheduled for an overlapping surgery."})
        if anaes and cls._clash("anaesthetist", anaes, start, end, instance):
            raise serializers.ValidationError({"anaesthetist": "Anaesthetist is already scheduled for an overlapping surgery."})

    @classmethod
    def save(cls, serializer, user):
        with transaction.atomic():
            room = serializer.validated_data.get("ot_room") or serializer.instance.ot_room
            OTRoom.objects.select_for_update().get(pk=room.pk)  # serialise bookings per room
            cls.validate(serializer.validated_data, serializer.instance)
            return serializer.save(created_by=user) if serializer.instance is None else serializer.save()

    @staticmethod
    def act(surgery, action, user):
        with transaction.atomic():
            if action == "start":
                if surgery.status not in ("scheduled", "pre_op"):
                    raise serializers.ValidationError("Only scheduled surgeries can be started.")
                checklist = getattr(surgery, "preop_checklist", None)
                if checklist is None or not checklist.is_complete:
                    raise serializers.ValidationError("The pre-operative checklist must be fully completed before starting.")
                surgery.status, surgery.actual_start = "in_progress", timezone.now()
                surgery.ot_room.status = "in_use"
            elif action == "complete":
                if surgery.status != "in_progress":
                    raise serializers.ValidationError("Only surgeries in progress can be completed.")
                surgery.status, surgery.actual_end = "completed", timezone.now()
                surgery.ot_room.status = "cleaning"
                MedicalRecordService.log(surgery.patient, "treatment", f"Surgery: {surgery.procedure_name}", surgery.notes, surgery.surgeon, "operation_theatre", surgery.pk, user)
            elif action in ("cancel", "postpone"):
                if surgery.status in ("completed", "cancelled", "in_progress"):
                    raise serializers.ValidationError(f"A {surgery.status} surgery cannot be {action}led.".replace("postponeled", "postponed"))
                surgery.status = "cancelled" if action == "cancel" else "postponed"
            else:
                raise serializers.ValidationError({"action": "Use start, complete, cancel or postpone."})
            surgery.ot_room.save(update_fields=["status", "updated_at"])
            surgery.save()
        return surgery
