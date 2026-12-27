from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from core.models import Sequence, TimeStampedModel


class Admission(TimeStampedModel):
    STATUS = [("admitted", "Admitted"), ("discharge_initiated", "Discharge initiated"), ("discharged", "Discharged")]
    TYPES = [("planned", "Planned"), ("emergency", "Emergency"), ("transfer_in", "Transfer in")]
    admission_no = models.CharField(max_length=24, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="admissions")
    attending_doctor = models.ForeignKey("doctors.Doctor", on_delete=models.PROTECT, related_name="admissions")
    department = models.ForeignKey("departments.Department", on_delete=models.PROTECT, related_name="admissions")
    bed = models.ForeignKey("wards.Bed", null=True, blank=True, on_delete=models.PROTECT, related_name="admissions")
    admission_type = models.CharField(max_length=15, choices=TYPES, default="planned")
    status = models.CharField(max_length=20, choices=STATUS, default="admitted")
    admitted_at = models.DateTimeField(default=timezone.now)
    expected_discharge_date = models.DateField(null=True, blank=True)
    discharged_at = models.DateTimeField(null=True, blank=True)
    provisional_diagnosis = models.CharField(max_length=255, blank=True)
    reason = models.TextField(blank=True)
    admitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-admitted_at"]
        indexes = [models.Index(fields=["status"])]
        constraints = [
            # A patient can only have one open admission at a time.
            models.UniqueConstraint(fields=["patient"], condition=~models.Q(status="discharged"), name="uniq_open_admission_per_patient"),
        ]

    def save(self, *args, **kwargs):
        if not self.admission_no:
            with transaction.atomic():
                self.admission_no = f"ADM{timezone.now().year}{Sequence.next('admission'):06d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.admission_no} — {self.patient.full_name}"


class BedHistory(TimeStampedModel):
    admission = models.ForeignKey(Admission, on_delete=models.CASCADE, related_name="bed_history")
    bed = models.ForeignKey("wards.Bed", on_delete=models.PROTECT, related_name="history")
    assigned_at = models.DateTimeField(default=timezone.now)
    released_at = models.DateTimeField(null=True, blank=True)
    reason = models.CharField(max_length=255, blank=True)
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-assigned_at"]
        verbose_name_plural = "bed history"

    def __str__(self):
        return f"{self.admission.admission_no} in {self.bed}"
