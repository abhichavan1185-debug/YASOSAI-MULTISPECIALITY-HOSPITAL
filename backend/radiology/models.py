from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from core.models import Sequence, TimeStampedModel


class RadiologyStudy(TimeStampedModel):
    MODALITIES = [("xray", "X-ray"), ("ct", "CT scan"), ("mri", "MRI"), ("ultrasound", "Ultrasound"), ("other", "Other")]
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=160)
    modality = models.CharField(max_length=12, choices=MODALITIES)
    body_part = models.CharField(max_length=80, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    preparation = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["modality", "name"]
        verbose_name_plural = "radiology studies"

    def __str__(self):
        return f"{self.name} ({self.get_modality_display()})"


class RadiologyOrder(TimeStampedModel):
    STATUS = [("requested", "Requested"), ("scheduled", "Scheduled"), ("in_progress", "In progress"), ("completed", "Completed"),
              ("reported", "Reported"), ("cancelled", "Cancelled")]
    PRIORITY = [("routine", "Routine"), ("urgent", "Urgent"), ("stat", "STAT")]
    order_number = models.CharField(max_length=24, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="radiology_orders")
    doctor = models.ForeignKey("doctors.Doctor", null=True, blank=True, on_delete=models.SET_NULL, related_name="radiology_orders")
    study = models.ForeignKey(RadiologyStudy, on_delete=models.PROTECT, related_name="orders")
    opd_visit = models.ForeignKey("opd.OPDVisit", null=True, blank=True, on_delete=models.SET_NULL, related_name="radiology_orders")
    admission = models.ForeignKey("admissions.Admission", null=True, blank=True, on_delete=models.SET_NULL, related_name="radiology_orders")
    status = models.CharField(max_length=15, choices=STATUS, default="requested")
    priority = models.CharField(max_length=10, choices=PRIORITY, default="routine")
    clinical_information = models.CharField(max_length=255, blank=True)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    technician = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="radiology_assignments")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-id"]

    def save(self, *args, **kwargs):
        if not self.order_number:
            with transaction.atomic():
                self.order_number = f"RAD{timezone.now().year}{Sequence.next('rad'):06d}"
                if not self.price:
                    self.price = self.study.price
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.order_number} {self.study.name}"


class RadiologyReport(TimeStampedModel):
    order = models.OneToOneField(RadiologyOrder, on_delete=models.CASCADE, related_name="report")
    findings = models.TextField()
    impression = models.TextField()
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_final = models.BooleanField(default=False)

    def __str__(self):
        return f"Report {self.order.order_number}"


class RadiologyImage(TimeStampedModel):
    order = models.ForeignKey(RadiologyOrder, on_delete=models.CASCADE, related_name="images")
    image = models.FileField(upload_to="radiology/%Y/%m/")
    caption = models.CharField(max_length=160, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return self.caption or f"Image for {self.order.order_number}"
