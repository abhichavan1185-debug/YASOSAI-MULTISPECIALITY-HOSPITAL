from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from core.models import Sequence, TimeStampedModel


class Supplier(TimeStampedModel):
    name = models.CharField(max_length=160, unique=True)
    contact_person = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    gstin = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class InventoryItem(TimeStampedModel):
    CATEGORIES = [("supply", "Medical supply"), ("consumable", "Consumable"), ("equipment", "Equipment"), ("general", "General")]
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=15, choices=CATEGORIES, default="supply")
    unit = models.CharField(max_length=20, default="pcs")
    quantity_on_hand = models.IntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=10)
    location = models.CharField(max_length=80, blank=True)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    expiry_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.CheckConstraint(condition=models.Q(quantity_on_hand__gte=0), name="inventory_qty_non_negative")]

    def __str__(self):
        return f"{self.name} ({self.code})"


class StockTransaction(TimeStampedModel):
    TYPES = [("in", "Stock in"), ("out", "Stock out"), ("adjust", "Adjustment")]
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name="transactions")
    txn_type = models.CharField(max_length=10, choices=TYPES)
    quantity = models.IntegerField(help_text="Positive number; direction is given by type (adjustments may be signed).")
    reference = models.CharField(max_length=120, blank=True)
    remarks = models.CharField(max_length=255, blank=True)
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.txn_type} {self.quantity} × {self.item.code}"


class StockTransfer(TimeStampedModel):
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name="transfers")
    quantity = models.PositiveIntegerField()
    from_location = models.CharField(max_length=80)
    to_location = models.CharField(max_length=80)
    remarks = models.CharField(max_length=255, blank=True)
    transferred_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return f"{self.quantity} × {self.item.code}: {self.from_location}→{self.to_location}"


class PurchaseOrder(TimeStampedModel):
    STATUS = [("draft", "Draft"), ("ordered", "Ordered"), ("partially_received", "Partially received"),
              ("received", "Received"), ("cancelled", "Cancelled")]
    po_number = models.CharField(max_length=24, unique=True, editable=False)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    status = models.CharField(max_length=20, choices=STATUS, default="draft")
    order_date = models.DateField(default=timezone.localdate)
    expected_date = models.DateField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-id"]

    def save(self, *args, **kwargs):
        if not self.po_number:
            with transaction.atomic():
                self.po_number = f"PO{timezone.now().year}{Sequence.next('po'):05d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    @property
    def total(self):
        return sum((i.quantity * i.unit_cost for i in self.items.all()), 0)

    def __str__(self):
        return self.po_number


class PurchaseOrderItem(TimeStampedModel):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name="po_items")
    quantity = models.PositiveIntegerField()
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    received_quantity = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.quantity} × {self.item.code} on {self.purchase_order.po_number}"


class GoodsReceipt(TimeStampedModel):
    grn_number = models.CharField(max_length=24, unique=True, editable=False)
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name="receipts")
    received_on = models.DateField(default=timezone.localdate)
    invoice_reference = models.CharField(max_length=80, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def save(self, *args, **kwargs):
        if not self.grn_number:
            with transaction.atomic():
                self.grn_number = f"GRN{timezone.now().year}{Sequence.next('grn'):05d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.grn_number


class GoodsReceiptItem(TimeStampedModel):
    receipt = models.ForeignKey(GoodsReceipt, on_delete=models.CASCADE, related_name="items")
    po_item = models.ForeignKey(PurchaseOrderItem, on_delete=models.PROTECT, related_name="receipt_items")
    quantity = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.quantity} × {self.po_item.item.code} on {self.receipt.grn_number}"
