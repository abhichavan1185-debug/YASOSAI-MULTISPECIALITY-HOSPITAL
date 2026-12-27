from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import TimeStampedModel


class MedicalRecord(TimeStampedModel):
    TYPES = [("consultation", "Consultation"), ("diagnosis", "Diagnosis"), ("prescription", "Prescription"), ("laboratory", "Laboratory report"),
             ("radiology", "Radiology report"), ("treatment", "Treatment"), ("discharge_summary", "Discharge summary"), ("note", "Clinical note")]
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="medical_records")
    doctor = models.ForeignKey("doctors.Doctor", null=True, blank=True, on_delete=models.SET_NULL, related_name="medical_records")
    record_type = models.CharField(max_length=20, choices=TYPES)
    title = models.CharField(max_length=200)
    summary = models.TextField(blank=True)
    source_app = models.CharField(max_length=40, blank=True)
    source_id = models.CharField(max_length=40, blank=True)
    recorded_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-recorded_at"]
        indexes = [models.Index(fields=["patient", "-recorded_at"])]

    def __str__(self):
        return f"{self.get_record_type_display()}: {self.title}"


class TreatmentHistory(TimeStampedModel):
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="treatments")
    doctor = models.ForeignKey("doctors.Doctor", null=True, blank=True, on_delete=models.SET_NULL, related_name="treatments")
    condition = models.CharField(max_length=200)
    treatment = models.TextField()
    started_on = models.DateField(default=timezone.localdate)
    ended_on = models.DateField(null=True, blank=True)
    outcome = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-started_on"]
        verbose_name_plural = "treatment history"

    def __str__(self):
        return f"{self.condition} ({self.patient.patient_id})"
