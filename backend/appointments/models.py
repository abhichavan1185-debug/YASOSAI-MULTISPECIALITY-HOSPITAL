from django.conf import settings
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel

INACTIVE_STATUSES = ["cancelled", "rescheduled", "no_show"]


class Appointment(TimeStampedModel):
    STATUS = [("scheduled", "Scheduled"), ("confirmed", "Confirmed"), ("checked_in", "Checked in"),
              ("completed", "Completed"), ("cancelled", "Cancelled"), ("no_show", "No show"), ("rescheduled", "Rescheduled")]
    TYPES = [("new", "New consultation"), ("follow_up", "Follow-up")]

    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="appointments")
    doctor = models.ForeignKey("doctors.Doctor", on_delete=models.PROTECT, related_name="appointments")
    department = models.ForeignKey("departments.Department", on_delete=models.PROTECT, related_name="appointments")
    appointment_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=15, choices=STATUS, default="scheduled")
    appointment_type = models.CharField(max_length=10, choices=TYPES, default="new")
    reason = models.CharField(max_length=255, blank=True)
    token_number = models.PositiveIntegerField(null=True, blank=True)
    follow_up_of = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="follow_ups")
    rescheduled_from = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="rescheduled_to")
    cancel_reason = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["appointment_date", "start_time"]
        indexes = [models.Index(fields=["appointment_date", "doctor"]), models.Index(fields=["status"])]
        constraints = [
            # Database-level double booking prevention: one active appointment per doctor slot.
            models.UniqueConstraint(
                fields=["doctor", "appointment_date", "start_time"],
                condition=~Q(status__in=INACTIVE_STATUSES),
                name="uniq_active_doctor_slot",
            ),
        ]

    def __str__(self):
        return f"{self.patient.patient_id} with {self.doctor} on {self.appointment_date} {self.start_time:%H:%M}"
