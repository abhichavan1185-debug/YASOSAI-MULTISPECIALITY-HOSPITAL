from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import TimeStampedModel

SHIFTS = [("morning", "Morning"), ("evening", "Evening"), ("night", "Night")]


class NursingAssignment(TimeStampedModel):
    admission = models.ForeignKey("admissions.Admission", on_delete=models.CASCADE, related_name="nursing_assignments")
    nurse = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="nursing_assignments")
    shift = models.CharField(max_length=10, choices=SHIFTS)
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.nurse} → {self.admission.admission_no} ({self.shift})"


class PatientVitals(TimeStampedModel):
    admission = models.ForeignKey("admissions.Admission", on_delete=models.CASCADE, related_name="vitals")
    recorded_at = models.DateTimeField(default=timezone.now)
    temperature_c = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    pulse_bpm = models.PositiveSmallIntegerField(null=True, blank=True)
    bp_systolic = models.PositiveSmallIntegerField(null=True, blank=True)
    bp_diastolic = models.PositiveSmallIntegerField(null=True, blank=True)
    respiratory_rate = models.PositiveSmallIntegerField(null=True, blank=True)
    spo2_percent = models.PositiveSmallIntegerField(null=True, blank=True)
    blood_glucose = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    pain_score = models.PositiveSmallIntegerField(null=True, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-recorded_at"]
        verbose_name_plural = "patient vitals"

    def __str__(self):
        return f"Vitals {self.admission.admission_no} {self.recorded_at:%Y-%m-%d %H:%M}"


class MedicationAdministration(TimeStampedModel):
    STATUS = [("scheduled", "Scheduled"), ("given", "Given"), ("held", "Held"), ("refused", "Refused"), ("missed", "Missed")]
    admission = models.ForeignKey("admissions.Admission", on_delete=models.CASCADE, related_name="medication_administrations")
    medicine = models.ForeignKey("pharmacy.Medicine", on_delete=models.PROTECT, related_name="administrations")
    dose = models.CharField(max_length=60)
    route = models.CharField(max_length=30, default="oral")
    scheduled_at = models.DateTimeField()
    administered_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="scheduled")
    administered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["scheduled_at"]

    def __str__(self):
        return f"{self.medicine.brand_name} {self.dose} ({self.status})"


class NursingNote(TimeStampedModel):
    admission = models.ForeignKey("admissions.Admission", on_delete=models.CASCADE, related_name="nursing_notes")
    category = models.CharField(max_length=40, default="general")
    note = models.TextField()
    written_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Note {self.admission.admission_no} {self.created_at:%Y-%m-%d}"


class CarePlan(TimeStampedModel):
    STATUS = [("active", "Active"), ("achieved", "Goal achieved"), ("discontinued", "Discontinued")]
    admission = models.ForeignKey("admissions.Admission", on_delete=models.CASCADE, related_name="care_plans")
    problem = models.CharField(max_length=200)
    goal = models.CharField(max_length=255)
    interventions = models.TextField()
    status = models.CharField(max_length=15, choices=STATUS, default="active")
    start_date = models.DateField(default=timezone.localdate)
    review_date = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return f"{self.problem} ({self.admission.admission_no})"
