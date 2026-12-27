from decimal import Decimal

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from core.models import Sequence, TimeStampedModel


class LabTest(TimeStampedModel):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=60, blank=True)
    sample_type = models.CharField(max_length=40, default="Blood")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    turnaround_hours = models.PositiveSmallIntegerField(default=24)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class LabTestParameter(TimeStampedModel):
    test = models.ForeignKey(LabTest, on_delete=models.CASCADE, related_name="parameters")
    name = models.CharField(max_length=120)
    unit = models.CharField(max_length=30, blank=True)
    ref_low = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    ref_high = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    critical_low = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    critical_high = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    reference_text = models.CharField(max_length=160, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["test", "name"], name="uniq_param_per_test")]

    def __str__(self):
        return f"{self.test.code}: {self.name}"

    def flag_for(self, value):
        """Returns normal / low / high / critical for a numeric value."""
        value = Decimal(value)
        if self.critical_low is not None and value < self.critical_low:
            return "critical"
        if self.critical_high is not None and value > self.critical_high:
            return "critical"
        if self.ref_low is not None and value < self.ref_low:
            return "low"
        if self.ref_high is not None and value > self.ref_high:
            return "high"
        return "normal"


class LabOrder(TimeStampedModel):
    STATUS = [("requested", "Requested"), ("sample_collected", "Sample collected"), ("in_progress", "In progress"),
              ("resulted", "Resulted"), ("verified", "Verified"), ("cancelled", "Cancelled")]
    PRIORITY = [("routine", "Routine"), ("urgent", "Urgent"), ("stat", "STAT")]
    order_number = models.CharField(max_length=24, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="lab_orders")
    doctor = models.ForeignKey("doctors.Doctor", null=True, blank=True, on_delete=models.SET_NULL, related_name="lab_orders")
    opd_visit = models.ForeignKey("opd.OPDVisit", null=True, blank=True, on_delete=models.SET_NULL, related_name="lab_orders")
    admission = models.ForeignKey("admissions.Admission", null=True, blank=True, on_delete=models.SET_NULL, related_name="lab_orders")
    status = models.CharField(max_length=20, choices=STATUS, default="requested")
    priority = models.CharField(max_length=10, choices=PRIORITY, default="routine")
    clinical_notes = models.CharField(max_length=255, blank=True)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_lab_orders")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["status"])]

    def save(self, *args, **kwargs):
        if not self.order_number:
            with transaction.atomic():
                self.order_number = f"LAB{timezone.now().year}{Sequence.next('lab'):06d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.order_number


class LabOrderItem(TimeStampedModel):
    order = models.ForeignKey(LabOrder, on_delete=models.CASCADE, related_name="items")
    test = models.ForeignKey(LabTest, on_delete=models.PROTECT, related_name="order_items")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["order", "test"], name="uniq_test_per_order")]

    def __str__(self):
        return f"{self.test.name} on {self.order.order_number}"


class LabSample(TimeStampedModel):
    STATUS = [("collected", "Collected"), ("received", "Received in lab"), ("processing", "Processing"), ("stored", "Stored"), ("discarded", "Discarded"), ("rejected", "Rejected")]
    order = models.ForeignKey(LabOrder, on_delete=models.CASCADE, related_name="samples")
    barcode = models.CharField(max_length=40, unique=True, editable=False)
    sample_type = models.CharField(max_length=40, default="Blood")
    status = models.CharField(max_length=12, choices=STATUS, default="collected")
    collected_at = models.DateTimeField(default=timezone.now)
    collected_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    notes = models.CharField(max_length=255, blank=True)

    def save(self, *args, **kwargs):
        if not self.barcode:
            with transaction.atomic():
                self.barcode = f"SMP{Sequence.next('sample'):08d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.barcode


class LabResult(TimeStampedModel):
    FLAGS = [("normal", "Normal"), ("low", "Low"), ("high", "High"), ("critical", "Critical"), ("n/a", "Not applicable")]
    order_item = models.ForeignKey(LabOrderItem, on_delete=models.CASCADE, related_name="results")
    parameter = models.ForeignKey(LabTestParameter, on_delete=models.PROTECT, related_name="results")
    value = models.CharField(max_length=120)
    numeric_value = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True, editable=False)
    flag = models.CharField(max_length=10, choices=FLAGS, default="n/a", editable=False)
    remarks = models.CharField(max_length=255, blank=True)
    entered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["order_item", "parameter"], name="uniq_result_per_param")]

    def save(self, *args, **kwargs):
        try:
            self.numeric_value = Decimal(str(self.value).strip())
            self.flag = self.parameter.flag_for(self.numeric_value)
        except Exception:
            self.numeric_value = None
            self.flag = "n/a"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.parameter.name}: {self.value}"
