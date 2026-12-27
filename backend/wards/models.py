from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import TimeStampedModel


class Ward(TimeStampedModel):
    TYPES = [
        ("general", "General ward"),
        ("semi_private", "Semi-private"),
        ("private", "Private room"),
        ("icu", "ICU"),
        ("hdu", "HDU"),
        ("nicu", "NICU"),
        ("emergency", "Emergency"),
        ("maternity", "Maternity"),
    ]
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=120, unique=True)
    ward_type = models.CharField(max_length=20, choices=TYPES, default="general")
    floor = models.CharField(max_length=20, blank=True)
    department = models.ForeignKey("departments.Department", null=True, blank=True, on_delete=models.SET_NULL, related_name="wards")
    in_charge = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="in_charge_wards")
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Bed(TimeStampedModel):
    STATUS = [
        ("available", "Available"),
        ("occupied", "Occupied"),
        ("reserved", "Reserved"),
        ("cleaning", "Cleaning"),
        ("maintenance", "Maintenance"),
    ]
    BED_TYPES = [
        ("general", "General"),
        ("semi_private", "Semi-Private"),
        ("private", "Private"),
        ("icu", "ICU"),
        ("hdu", "HDU"),
        ("nicu", "NICU"),
        ("emergency", "Emergency"),
        ("isolation", "Isolation"),
        ("maternity", "Maternity"),
    ]
    ward = models.ForeignKey(Ward, on_delete=models.PROTECT, related_name="beds")
    bed_number = models.CharField(max_length=20)
    bed_type = models.CharField(max_length=20, choices=BED_TYPES, default="general")
    status = models.CharField(max_length=15, choices=STATUS, default="available")
    daily_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    nursing_charge_per_day = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["ward", "bed_number"]
        constraints = [models.UniqueConstraint(fields=["ward", "bed_number"], name="uniq_bed_in_ward")]

    def __str__(self):
        return f"{self.ward.name} / Bed {self.bed_number}"


class BedMaintenanceLog(TimeStampedModel):
    STATUS = [("open", "In Maintenance"), ("completed", "Completed")]
    bed = models.ForeignKey(Bed, on_delete=models.CASCADE, related_name="maintenance_logs")
    reason = models.CharField(max_length=255)
    status = models.CharField(max_length=15, choices=STATUS, default="open")
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    started_at = models.DateTimeField(default=timezone.now)
    expected_completion = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    resolution_notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.bed.bed_number} ({self.status}) — {self.reason}"
