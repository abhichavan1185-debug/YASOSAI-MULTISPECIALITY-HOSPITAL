from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from core.models import Sequence, TimeStampedModel


class EmergencyCase(TimeStampedModel):
    STATUS = [("waiting", "Waiting for triage"), ("triaged", "Triaged"), ("under_treatment", "Under treatment"), ("admitted", "Admitted"),
              ("discharged", "Discharged from ER"), ("referred", "Referred out"), ("deceased", "Deceased")]
    ARRIVAL = [("walk_in", "Walk-in"), ("ambulance", "Ambulance"), ("police", "Police"), ("referred", "Referred")]
    TRIAGE = [(1, "1 – Resuscitation"), (2, "2 – Emergent"), (3, "3 – Urgent"), (4, "4 – Less urgent"), (5, "5 – Non-urgent")]
    case_number = models.CharField(max_length=24, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", null=True, blank=True, on_delete=models.PROTECT, related_name="emergency_cases")
    unidentified_name = models.CharField(max_length=120, blank=True, help_text="Use when the patient cannot be identified yet.")
    unidentified_age_estimate = models.PositiveSmallIntegerField(null=True, blank=True)
    arrival_mode = models.CharField(max_length=12, choices=ARRIVAL, default="walk_in")
    arrived_at = models.DateTimeField(default=timezone.now)
    chief_complaint = models.CharField(max_length=255)
    triage_level = models.PositiveSmallIntegerField(choices=TRIAGE, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="waiting")
    assigned_doctor = models.ForeignKey("doctors.Doctor", null=True, blank=True, on_delete=models.SET_NULL, related_name="emergency_cases")
    bed = models.ForeignKey("wards.Bed", null=True, blank=True, on_delete=models.SET_NULL, related_name="emergency_cases")
    admission = models.OneToOneField("admissions.Admission", null=True, blank=True, on_delete=models.SET_NULL, related_name="emergency_case")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["triage_level", "arrived_at"]
        indexes = [models.Index(fields=["status"])]

    def save(self, *args, **kwargs):
        if not self.case_number:
            with transaction.atomic():
                self.case_number = f"ER{timezone.now().year}{Sequence.next('emergency'):06d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        who = self.patient.full_name if self.patient_id else (self.unidentified_name or "Unidentified")
        return f"{self.case_number} — {who}"


class TriageAssessment(TimeStampedModel):
    case = models.ForeignKey(EmergencyCase, on_delete=models.CASCADE, related_name="assessments")
    triage_level = models.PositiveSmallIntegerField(choices=EmergencyCase.TRIAGE)
    temperature_c = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    pulse_bpm = models.PositiveSmallIntegerField(null=True, blank=True)
    bp_systolic = models.PositiveSmallIntegerField(null=True, blank=True)
    bp_diastolic = models.PositiveSmallIntegerField(null=True, blank=True)
    spo2_percent = models.PositiveSmallIntegerField(null=True, blank=True)
    gcs_score = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)
    assessed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return f"Triage {self.case.case_number} L{self.triage_level}"


class EmergencyTreatment(TimeStampedModel):
    case = models.ForeignKey(EmergencyCase, on_delete=models.CASCADE, related_name="treatments")
    treatment = models.TextField()
    performed_at = models.DateTimeField(default=timezone.now)
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["performed_at"]

    def __str__(self):
        return f"Treatment {self.case.case_number}"
