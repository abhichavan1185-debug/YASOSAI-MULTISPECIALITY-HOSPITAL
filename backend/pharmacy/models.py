from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from core.models import Sequence, TimeStampedModel


class Medicine(TimeStampedModel):
    FORMS = [("tablet", "Tablet"), ("capsule", "Capsule"), ("syrup", "Syrup"), ("injection", "Injection"), ("ointment", "Ointment"),
             ("drops", "Drops"), ("inhaler", "Inhaler"), ("infusion", "IV infusion"), ("other", "Other")]
    code = models.CharField(max_length=40, unique=True)
    brand_name = models.CharField(max_length=160)
    generic_name = models.CharField(max_length=160)
    form = models.CharField(max_length=15, choices=FORMS, default="tablet")
    strength = models.CharField(max_length=60, blank=True)
    manufacturer = models.CharField(max_length=120, blank=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reorder_level = models.PositiveIntegerField(default=20)
    requires_prescription = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["brand_name"]
        indexes = [models.Index(fields=["generic_name"]), models.Index(fields=["brand_name"])]

    def __str__(self):
        return f"{self.brand_name} {self.strength} ({self.generic_name})".replace("  ", " ")


class MedicineBatch(TimeStampedModel):
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="batches")
    batch_number = models.CharField(max_length=60)
    expiry_date = models.DateField()
    quantity_received = models.PositiveIntegerField()
    quantity_available = models.PositiveIntegerField()
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    mrp = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    supplier = models.ForeignKey("inventory.Supplier", null=True, blank=True, on_delete=models.SET_NULL, related_name="medicine_batches")
    received_on = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ["expiry_date"]
        verbose_name_plural = "medicine batches"
        constraints = [
            models.UniqueConstraint(fields=["medicine", "batch_number"], name="uniq_medicine_batch"),
            models.CheckConstraint(condition=models.Q(quantity_available__lte=models.F("quantity_received")), name="batch_available_lte_received"),
        ]

    def __str__(self):
        return f"{self.medicine.brand_name} batch {self.batch_number}"


class Prescription(TimeStampedModel):
    STATUS = [("issued", "Issued"), ("partially_dispensed", "Partially dispensed"), ("dispensed", "Dispensed"), ("cancelled", "Cancelled")]
    rx_number = models.CharField(max_length=24, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="prescriptions")
    doctor = models.ForeignKey("doctors.Doctor", on_delete=models.PROTECT, related_name="prescriptions")
    opd_visit = models.ForeignKey("opd.OPDVisit", null=True, blank=True, on_delete=models.SET_NULL, related_name="prescriptions")
    admission = models.ForeignKey("admissions.Admission", null=True, blank=True, on_delete=models.SET_NULL, related_name="prescriptions")
    status = models.CharField(max_length=20, choices=STATUS, default="issued")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-id"]

    def save(self, *args, **kwargs):
        if not self.rx_number:
            with transaction.atomic():
                self.rx_number = f"RX{timezone.now().year}{Sequence.next('rx'):06d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.rx_number


class PrescriptionItem(TimeStampedModel):
    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name="items")
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="prescription_items")
    dosage = models.CharField(max_length=60)
    frequency = models.CharField(max_length=60)
    duration_days = models.PositiveSmallIntegerField(default=1)
    quantity = models.PositiveIntegerField()
    dispensed_quantity = models.PositiveIntegerField(default=0)
    instructions = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.medicine.brand_name} × {self.quantity}"


class Dispense(TimeStampedModel):
    dispense_number = models.CharField(max_length=24, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="dispenses")
    prescription = models.ForeignKey(Prescription, null=True, blank=True, on_delete=models.PROTECT, related_name="dispenses")
    admission = models.ForeignKey("admissions.Admission", null=True, blank=True, on_delete=models.SET_NULL, related_name="dispenses")
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    dispensed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-id"]
        verbose_name_plural = "dispenses"

    def save(self, *args, **kwargs):
        if not self.dispense_number:
            with transaction.atomic():
                self.dispense_number = f"DSP{timezone.now().year}{Sequence.next('dispense'):06d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.dispense_number


class DispenseItem(TimeStampedModel):
    dispense = models.ForeignKey(Dispense, on_delete=models.CASCADE, related_name="items")
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="dispense_items")
    batch = models.ForeignKey(MedicineBatch, on_delete=models.PROTECT, related_name="dispense_items")
    quantity = models.PositiveIntegerField()
    returned_quantity = models.PositiveIntegerField(default=0)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def amount(self):
        return (self.quantity - self.returned_quantity) * self.unit_price

    def __str__(self):
        return f"{self.quantity} × {self.medicine.brand_name}"


class MedicineReturn(TimeStampedModel):
    dispense_item = models.ForeignKey(DispenseItem, on_delete=models.PROTECT, related_name="returns")
    quantity = models.PositiveIntegerField()
    reason = models.CharField(max_length=255)
    restock = models.BooleanField(default=True, help_text="Return the quantity to batch stock (untick when damaged/expired).")
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    returned_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return f"Return {self.quantity} × {self.dispense_item.medicine.brand_name}"
