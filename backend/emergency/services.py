from django.db import transaction
from rest_framework import serializers

from accounts.roles import Role
from admissions.services import AdmissionService
from notifications.services import NotificationService
from wards.models import Bed

from .models import EmergencyCase, TriageAssessment


class EmergencyService:
    @staticmethod
    def validate(attrs, instance=None):
        patient = attrs.get("patient", instance.patient if instance else None)
        name = attrs.get("unidentified_name", instance.unidentified_name if instance else "")
        if patient is None and not name:
            raise serializers.ValidationError("Provide a registered patient or a placeholder name for an unidentified patient.")

    @staticmethod
    def triage(case, data, user):
        level = int(data.get("triage_level") or 0)
        if level not in (1, 2, 3, 4, 5):
            raise serializers.ValidationError({"triage_level": "Triage level must be 1 to 5."})
        with transaction.atomic():
            a = TriageAssessment.objects.create(
                case=case, triage_level=level, assessed_by=user, notes=data.get("notes", ""),
                **{k: data[k] for k in ("temperature_c", "pulse_bpm", "bp_systolic", "bp_diastolic", "spo2_percent", "gcs_score") if data.get(k) not in (None, "")})
            case.triage_level = level
            if case.status == "waiting":
                case.status = "triaged"
            case.save(update_fields=["triage_level", "status", "updated_at"])
            if level <= 2:
                NotificationService.notify_roles([Role.DOCTOR], f"Emergency {case.case_number}: triage level {level}", case.chief_complaint, "critical", "emergency", "/emergency/emergency-cases")
        return a

    @staticmethod
    def assign_doctor(case, doctor):
        case.assigned_doctor = doctor
        if case.status in ("waiting", "triaged"):
            case.status = "under_treatment"
        case.save(update_fields=["assigned_doctor", "status", "updated_at"])
        if doctor.user_id:
            NotificationService.notify(doctor.user, f"Emergency case assigned: {case.case_number}", case.chief_complaint, "warning", "emergency")
        return case

    @staticmethod
    def allocate_bed(case, bed):
        with transaction.atomic():
            bed = Bed.objects.select_for_update().get(pk=bed.pk)
            if bed.status != "available":
                raise serializers.ValidationError({"bed": "This bed is not available."})
            if case.bed_id:
                Bed.objects.filter(pk=case.bed_id, status="reserved").update(status="available")
            bed.status = "reserved"
            bed.save(update_fields=["status", "updated_at"])
            case.bed = bed
            case.save(update_fields=["bed", "updated_at"])
        return case

    @staticmethod
    def convert_to_admission(case, user, *, doctor, department, diagnosis="", patient=None, bed=None):
        if case.admission_id:
            raise serializers.ValidationError("This case has already been admitted.")
        if case.patient_id is None:
            if patient is None:
                raise serializers.ValidationError({"patient": "Register or select the patient record before admission."})
            case.patient = patient
        with transaction.atomic():
            admission = AdmissionService.create_admission(
                user, bed=bed or case.bed, patient=case.patient, attending_doctor=doctor, department=department,
                admission_type="emergency", provisional_diagnosis=diagnosis or case.chief_complaint, reason=f"Converted from {case.case_number}")
            case.admission, case.status = admission, "admitted"
            case.save()
        return admission
