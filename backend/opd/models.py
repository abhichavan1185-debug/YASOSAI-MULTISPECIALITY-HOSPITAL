from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class OPDVisit(TimeStampedModel):
    STATUS = [("waiting", "Waiting"), ("in_consultation", "In consultation"), ("completed", "Completed"), ("cancelled", "Cancelled")]
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="opd_visits")
    doctor = models.ForeignKey("doctors.Doctor", on_delete=models.PROTECT, related_name="opd_visits")
    department = models.ForeignKey("departments.Department", on_delete=models.PROTECT, related_name="opd_visits")
    appointment = models.OneToOneField("appointments.Appointment", null=True, blank=True, on_delete=models.SET_NULL, related_name="opd_visit")
    visit_date = models.DateField()
    token_number = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=STATUS, default="waiting")
    chief_complaint = models.CharField(max_length=255, blank=True)
    is_follow_up = models.BooleanField(default=False)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-visit_date", "token_number"]
        verbose_name = "OPD visit"
        constraints = [models.UniqueConstraint(fields=["doctor", "visit_date", "token_number"], name="uniq_opd_token")]

    def __str__(self):
        return f"OPD #{self.token_number} {self.patient.patient_id} {self.visit_date}"


class OPDVitals(TimeStampedModel):
    visit = models.ForeignKey(OPDVisit, on_delete=models.CASCADE, related_name="vitals")
    temperature_c = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    pulse_bpm = models.PositiveSmallIntegerField(null=True, blank=True)
    bp_systolic = models.PositiveSmallIntegerField(null=True, blank=True)
    bp_diastolic = models.PositiveSmallIntegerField(null=True, blank=True)
    respiratory_rate = models.PositiveSmallIntegerField(null=True, blank=True)
    spo2_percent = models.PositiveSmallIntegerField(null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    height_cm = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name = "OPD vitals"
        verbose_name_plural = "OPD vitals"

    def __str__(self):
        return f"Vitals for {self.visit}"


class Consultation(TimeStampedModel):
    visit = models.OneToOneField(OPDVisit, on_delete=models.CASCADE, related_name="consultation")
    diagnosis = models.CharField(max_length=255, blank=True)
    icd_code = models.CharField(max_length=20, blank=True)
    clinical_notes = models.TextField(blank=True)
    advice = models.TextField(blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return f"Consultation {self.visit}"


class InvestigationRequest(TimeStampedModel):
    KINDS = [("laboratory", "Laboratory"), ("radiology", "Radiology"), ("other", "Other")]
    STATUS = [("requested", "Requested"), ("ordered", "Ordered"), ("completed", "Completed"), ("cancelled", "Cancelled")]
    visit = models.ForeignKey(OPDVisit, on_delete=models.CASCADE, related_name="investigations")
    kind = models.CharField(max_length=15, choices=KINDS)
    name = models.CharField(max_length=160)
    notes = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="requested")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return f"{self.name} for {self.visit}"
