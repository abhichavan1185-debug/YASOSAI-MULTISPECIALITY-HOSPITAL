from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class DischargeRequest(TimeStampedModel):
    STATUS = [("requested", "Requested"), ("doctor_approved", "Doctor approved"), ("billing_cleared", "Billing cleared"),
              ("completed", "Completed"), ("rejected", "Rejected")]
    admission = models.OneToOneField("admissions.Admission", on_delete=models.PROTECT, related_name="discharge_request")
    status = models.CharField(max_length=20, choices=STATUS, default="requested")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    remarks = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"Discharge {self.admission.admission_no} ({self.status})"


class DischargeSummary(TimeStampedModel):
    CONDITIONS = [("recovered", "Recovered"), ("improved", "Improved"), ("stable", "Stable"), ("referred", "Referred"), ("lama", "Left against medical advice"), ("deceased", "Deceased")]
    request = models.OneToOneField(DischargeRequest, on_delete=models.CASCADE, related_name="summary")
    final_diagnosis = models.CharField(max_length=255)
    treatment_summary = models.TextField()
    medication_summary = models.TextField(blank=True)
    discharge_instructions = models.TextField(blank=True)
    condition_at_discharge = models.CharField(max_length=15, choices=CONDITIONS, default="improved")
    follow_up_date = models.DateField(null=True, blank=True)
    follow_up_notes = models.CharField(max_length=255, blank=True)
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name_plural = "discharge summaries"

    def __str__(self):
        return f"Summary {self.request.admission.admission_no}"
