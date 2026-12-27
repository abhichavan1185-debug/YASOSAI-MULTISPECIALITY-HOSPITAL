from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from core.models import Sequence
from medical_records.services import MedicalRecordService

from .models import OPDVisit


class OPDService:
    @staticmethod
    def validate(attrs, instance=None):
        doctor = attrs.get("doctor") or (instance.doctor if instance else None)
        dept = attrs.get("department") or (instance.department if instance else None)
        if doctor and dept and doctor.department_id != dept.id:
            raise serializers.ValidationError({"department": "The selected doctor does not belong to this department."})

    @staticmethod
    def next_token(doctor_id, day):
        return Sequence.next(f"opd-token:{doctor_id}:{day.isoformat()}")

    @classmethod
    def register(cls, serializer, user):
        day = serializer.validated_data["visit_date"]
        doctor = serializer.validated_data["doctor"]
        with transaction.atomic():
            return serializer.save(token_number=cls.next_token(doctor.pk, day), created_by=user)

    @classmethod
    def register_from_appointment(cls, appt, user):
        existing = OPDVisit.objects.filter(appointment=appt).first()
        if existing:
            return existing
        with transaction.atomic():
            return OPDVisit.objects.create(
                patient=appt.patient, doctor=appt.doctor, department=appt.department, appointment=appt,
                visit_date=appt.appointment_date, token_number=cls.next_token(appt.doctor_id, appt.appointment_date),
                chief_complaint=appt.reason, is_follow_up=appt.appointment_type == "follow_up", created_by=user)

    @staticmethod
    def start(visit):
        if visit.status != "waiting":
            raise serializers.ValidationError("Only waiting visits can be started.")
        visit.status = "in_consultation"
        visit.started_at = timezone.now()
        visit.save(update_fields=["status", "started_at", "updated_at"])
        return visit

    @staticmethod
    def complete(visit, user):
        if visit.status != "in_consultation":
            raise serializers.ValidationError("Only visits in consultation can be completed.")
        with transaction.atomic():
            visit.status = "completed"
            visit.completed_at = timezone.now()
            visit.save(update_fields=["status", "completed_at", "updated_at"])
            if visit.appointment_id:
                visit.appointment.status = "completed"
                visit.appointment.save(update_fields=["status", "updated_at"])
            consult = getattr(visit, "consultation", None)
            MedicalRecordService.log(
                visit.patient, "consultation", f"OPD consultation — {visit.department.name}",
                summary=(f"Diagnosis: {consult.diagnosis}\n{consult.clinical_notes}" if consult else visit.chief_complaint),
                doctor=visit.doctor, source_app="opd", source_id=visit.pk, user=user)
        return visit
