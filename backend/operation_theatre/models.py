from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from core.models import TimeStampedModel


class OTRoom(TimeStampedModel):
    STATUS = [("available", "Available"), ("in_use", "In use"), ("cleaning", "Cleaning"), ("maintenance", "Maintenance")]
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=80, unique=True)
    floor = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=15, choices=STATUS, default="available")
    equipment_notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "OT room"

    def __str__(self):
        return self.name


class Surgery(TimeStampedModel):
    STATUS = [("scheduled", "Scheduled"), ("pre_op", "Pre-op"), ("in_progress", "In progress"), ("completed", "Completed"), ("cancelled", "Cancelled"), ("postponed", "Postponed")]
    PRIORITY = [("elective", "Elective"), ("urgent", "Urgent"), ("emergency", "Emergency")]
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="surgeries")
    admission = models.ForeignKey("admissions.Admission", null=True, blank=True, on_delete=models.SET_NULL, related_name="surgeries")
    procedure_name = models.CharField(max_length=200)
    ot_room = models.ForeignKey(OTRoom, on_delete=models.PROTECT, related_name="surgeries")
    surgeon = models.ForeignKey("doctors.Doctor", on_delete=models.PROTECT, related_name="surgeries_as_surgeon")
    anaesthetist = models.ForeignKey("doctors.Doctor", null=True, blank=True, on_delete=models.PROTECT, related_name="surgeries_as_anaesthetist")
    scheduled_start = models.DateTimeField()
    scheduled_end = models.DateTimeField()
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=STATUS, default="scheduled")
    priority = models.CharField(max_length=10, choices=PRIORITY, default="elective")
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["scheduled_start"]
        verbose_name_plural = "surgeries"

    def clean(self):
        if self.scheduled_end <= self.scheduled_start:
            raise ValidationError("Scheduled end must be after start.")

    def __str__(self):
        return f"{self.procedure_name} — {self.patient.patient_id}"


class PreOpChecklist(TimeStampedModel):
    surgery = models.OneToOneField(Surgery, on_delete=models.CASCADE, related_name="preop_checklist")
    consent_signed = models.BooleanField(default=False)
    fasting_confirmed = models.BooleanField(default=False)
    site_marked = models.BooleanField(default=False)
    allergies_checked = models.BooleanField(default=False)
    investigations_reviewed = models.BooleanField(default=False)
    blood_arranged = models.BooleanField(default=False)
    anaesthesia_cleared = models.BooleanField(default=False)
    notes = models.CharField(max_length=255, blank=True)
    completed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name = "pre-operative checklist"

    @property
    def is_complete(self):
        return all([self.consent_signed, self.fasting_confirmed, self.site_marked, self.allergies_checked,
                    self.investigations_reviewed, self.anaesthesia_cleared])

    def __str__(self):
        return f"Checklist for {self.surgery}"


class PostOpNote(TimeStampedModel):
    surgery = models.ForeignKey(Surgery, on_delete=models.CASCADE, related_name="postop_notes")
    procedure_performed = models.TextField()
    complications = models.TextField(blank=True)
    recovery_instructions = models.TextField(blank=True)
    written_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name = "post-operative note"

    def __str__(self):
        return f"Post-op note for {self.surgery}"
