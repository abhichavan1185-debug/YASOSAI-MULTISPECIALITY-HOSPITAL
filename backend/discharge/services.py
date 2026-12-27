from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from accounts.roles import Role
from admissions.models import Admission
from admissions.services import AdmissionService
from billing.models import Invoice
from billing.services import BillingService
from medical_records.services import MedicalRecordService

from .models import DischargeRequest, DischargeSummary


class DischargeService:
    @staticmethod
    def initiate(admission, user, remarks=""):
        with transaction.atomic():
            adm = Admission.objects.select_for_update().get(pk=admission.pk)
            if adm.status == "discharged":
                raise serializers.ValidationError("This patient is already discharged.")
            if DischargeRequest.objects.filter(admission=adm).exists():
                raise serializers.ValidationError("A discharge request already exists for this admission.")
            req = DischargeRequest.objects.create(admission=adm, requested_by=user, remarks=remarks)
            adm.status = "discharge_initiated"
            adm.save(update_fields=["status", "updated_at"])
        return req

    @staticmethod
    def upsert_summary(req, data, user):
        if user.role not in Role.ADMINS + (Role.DOCTOR,):
            raise serializers.ValidationError("Only a doctor or administrator can write or update a discharge summary.")
        if req.status == "completed":
            raise serializers.ValidationError("Completed discharge summaries cannot be modified.")
        defaults = {
            "final_diagnosis": (data.get("final_diagnosis") or "").strip(),
            "treatment_summary": (data.get("treatment_summary") or "").strip(),
            "medication_summary": data.get("medication_summary", "") or "",
            "discharge_instructions": data.get("discharge_instructions", "") or "",
            "condition_at_discharge": data.get("condition_at_discharge") or "improved",
            "follow_up_date": data.get("follow_up_date") or None,
            "follow_up_notes": data.get("follow_up_notes", "") or "",
            "prepared_by": user,
        }
        if not defaults["final_diagnosis"] or not defaults["treatment_summary"]:
            raise serializers.ValidationError({"detail": "Final diagnosis and treatment summary are required."})
        with transaction.atomic():
            summary, _ = DischargeSummary.objects.update_or_create(request=req, defaults=defaults)
        return summary

    @staticmethod
    def approve(req, user):
        if user.role not in Role.ADMINS + (Role.DOCTOR,):
            raise serializers.ValidationError("Only a doctor or administrator can approve a discharge.")
        with transaction.atomic():
            locked = DischargeRequest.objects.select_for_update().select_related("admission").get(pk=req.pk)
            if locked.status == "doctor_approved":
                raise serializers.ValidationError("This discharge request is already approved.")
            if locked.status != "requested":
                raise serializers.ValidationError("Only requested discharges can be approved.")
            if not DischargeSummary.objects.filter(request=locked).exists():
                raise serializers.ValidationError("Complete the discharge summary before approval.")
            locked.status = "doctor_approved"
            locked.approved_by = user
            locked.approved_at = timezone.now()
            locked.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
        return locked

    @staticmethod
    def outstanding(admission):
        return (Invoice.objects.filter(admission=admission).exclude(status="cancelled").aggregate(s=Sum("balance_due"))["s"] or 0)

    @classmethod
    def clear_billing(cls, req, user, force=False, reason=""):
        req.refresh_from_db()
        if req.status != "doctor_approved":
            raise serializers.ValidationError("Doctor approval is required before billing clearance.")
        BillingService.generate_ipd_invoice(req.admission, user)
        with transaction.atomic():
            locked = DischargeRequest.objects.select_for_update().select_related("admission").get(pk=req.pk)
            if locked.status != "doctor_approved":
                raise serializers.ValidationError("Doctor approval is required before billing clearance.")
            due = cls.outstanding(locked.admission)
            if due > 0:
                if not force:
                    raise serializers.ValidationError({"detail": f"Outstanding balance of ₹{due} must be settled before discharge.", "balance_due": str(due)})
                if user.role not in Role.ADMINS or not reason.strip():
                    raise serializers.ValidationError("Only an administrator can waive an outstanding balance, and a reason is required.")
            locked.status = "billing_cleared"
            locked.remarks = (locked.remarks + (f" Waived {due}: {reason}" if due > 0 else "")).strip()[:255]
            locked.save(update_fields=["status", "remarks", "updated_at"])
        return locked

    @staticmethod
    def complete(req, user):
        with transaction.atomic():
            locked = DischargeRequest.objects.select_for_update().select_related("admission__patient", "admission__attending_doctor").get(pk=req.pk)
            if locked.status == "completed":
                raise serializers.ValidationError("This discharge is already completed.")
            if locked.status != "billing_cleared":
                raise serializers.ValidationError("Billing must be cleared before the patient can be discharged.")
            adm = Admission.objects.select_for_update().get(pk=locked.admission_id)
            if adm.status == "discharged":
                raise serializers.ValidationError("This admission is already discharged.")
            now = timezone.now()
            adm.status = "discharged"
            adm.discharged_at = now
            adm.save(update_fields=["status", "discharged_at", "updated_at"])
            AdmissionService.release_bed(adm)
            locked.status = "completed"
            locked.completed_at = now
            locked.save(update_fields=["status", "completed_at", "updated_at"])
            s = getattr(locked, "summary", None)
            if s:
                MedicalRecordService.log(
                    adm.patient,
                    "discharge_summary",
                    f"Discharge summary {adm.admission_no}",
                    f"Diagnosis: {s.final_diagnosis}\n{s.treatment_summary}",
                    adm.attending_doctor,
                    "discharge",
                    locked.pk,
                    user,
                )
        return locked

    @classmethod
    def finalize(cls, req, user, force=False, reason=""):
        """Clears billing (when doctor_approved) and immediately completes discharge to release the bed."""
        req.refresh_from_db()
        if req.status == "doctor_approved":
            if user.role not in Role.ADMINS + (Role.BILLING_EXECUTIVE,):
                raise PermissionDenied("Only billing or administrative staff can clear billing for discharge.")
            req = cls.clear_billing(req, user, force=force, reason=reason)
        if req.status == "billing_cleared":
            return cls.complete(req, user)
        if req.status == "completed":
            raise serializers.ValidationError("This discharge is already completed.")
        raise serializers.ValidationError("Doctor approval is required before discharge can be finalized.")
