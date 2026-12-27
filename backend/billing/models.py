from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.db import models, transaction
from django.db.models import Sum
from django.utils import timezone

from core.models import Sequence, TimeStampedModel

ZERO = Decimal("0.00")
ONE_HUNDRED = Decimal("100.00")
TWO = Decimal("2.00")

CATEGORIES = [
    ("consultation", "Consultation"),
    ("room", "Room / Bed Charges"),
    ("nursing", "Nursing Care"),
    ("laboratory", "Laboratory"),
    ("pharmacy", "Pharmacy / Medicines"),
    ("radiology", "Radiology / Imaging"),
    ("procedure", "Procedure / OT / Surgery"),
    ("icu", "ICU / Critical Care"),
    ("emergency", "Emergency Services"),
    ("miscellaneous", "Miscellaneous"),
    ("other", "Other"),
]

INVOICE_TYPES = [
    ("opd", "OPD Consultation Invoice"),
    ("ipd", "IPD Admission Invoice"),
    ("pharmacy", "Pharmacy Invoice"),
    ("laboratory", "Laboratory Invoice"),
    ("radiology", "Radiology Invoice"),
    ("surgery", "Surgery Invoice"),
    ("icu", "ICU Invoice"),
    ("nursing", "Nursing Charges Invoice"),
    ("emergency", "Emergency Invoice"),
    ("bed", "Bed Charges Invoice"),
    ("doctor_consultation", "Doctor Consultation Invoice"),
    ("procedure", "Procedure Charges Invoice"),
    ("discharge", "Discharge Final Bill"),
    ("miscellaneous", "Miscellaneous Hospital Invoice"),
    ("other", "Other Invoice"),
]

INVOICE_STATUS = [
    ("draft", "Draft"),
    ("issued", "Issued / Pending"),
    ("partially_paid", "Partially Paid"),
    ("paid", "Paid"),
    ("overdue", "Overdue"),
    ("cancelled", "Cancelled"),
    ("refunded", "Refunded"),
]

TAX_TYPES = [
    ("exempt", "GST Exempt (Healthcare)"),
    ("taxable", "Taxable (GST Applicable)"),
    ("zero_rated", "Zero Rated (0%)"),
    ("non_gst", "Non-GST Supply"),
]

PAYMENT_METHODS = [
    ("cash", "Cash"),
    ("card", "Card (Debit / Credit)"),
    ("upi", "UPI / QR Code"),
    ("debit_card", "Debit Card"),
    ("credit_card", "Credit Card"),
    ("bank_transfer", "Bank Transfer (NEFT/RTGS/IMPS)"),
    ("cheque", "Cheque / DD"),
    ("insurance", "TPA / Insurance"),
    ("corporate_billing", "Corporate / Credit Billing"),
    ("advance_adjustment", "Advance Adjustment"),
    ("other", "Other"),
]

PAYMENT_TYPES = [
    ("payment", "Payment Received"),
    ("advance", "Advance Deposit"),
    ("refund", "Refund Issued"),
]

PAYMENT_VERIFICATION = [
    ("verified", "Verified"),
    ("pending_verification", "Pending Verification"),
    ("failed", "Failed"),
]

BED_BILLING_RULES = [
    ("ceil_24h", "24-hour cycle (minimum 1 day, partial day rounded up)"),
    ("calendar_days", "Calendar days (inclusive of admission and release dates)"),
]


class HospitalSettings(TimeStampedModel):
    """Editable hospital information configured by administrators and printed on every invoice."""
    name = models.CharField(max_length=200, default="YASOSAI MULTISPECIALITY HOSPITAL")
    tagline = models.CharField(max_length=255, default="Center for Advanced Healthcare & Clinical Excellence", blank=True)
    location = models.CharField(max_length=120, default="Nanded, Maharashtra, India")
    address = models.TextField(default="VIP Road, Near Shivaji Chowk, Nanded - 431602, Maharashtra, India")
    contact_number = models.CharField(max_length=80, default="+91 2462 250000 / +91 98765 43210")
    emergency_contact = models.CharField(max_length=80, default="+91 2462 251111", blank=True)
    email = models.EmailField(default="contact@yasosaihospital.com")
    website = models.URLField(default="https://www.yasosaihospital.com", blank=True)
    gstin = models.CharField(max_length=20, default="", blank=True, help_text="e.g. 27AAACY1234F1Z5 (Maharashtra)")
    pan_number = models.CharField(max_length=15, default="", blank=True, help_text="e.g. AAACY1234F")
    state_name = models.CharField(max_length=80, default="Maharashtra")
    state_code = models.CharField(max_length=5, default="27", help_text="GST State Code (27 for Maharashtra)")
    logo_url = models.CharField(max_length=255, default="", blank=True)
    bed_billing_rule = models.CharField(max_length=25, choices=BED_BILLING_RULES, default="ceil_24h")
    terms_and_conditions = models.TextField(
        default="1. Healthcare clinical services are generally exempt from GST under Notification No. 12/2017-CT(R).\n"
                "2. Medicines, supplies, and room charges are billed as per applicable GST laws.\n"
                "3. Payments once made are non-refundable except under authorized administrative approval.\n"
                "4. All disputes are subject to Nanded jurisdiction only."
    )

    class Meta:
        verbose_name = "Hospital Setting"
        verbose_name_plural = "Hospital Settings"

    def __str__(self):
        return f"{self.name} ({self.location})"

    @classmethod
    def get_settings(cls):
        settings_obj, _ = cls.objects.get_or_create(id=1)
        return settings_obj


class TaxConfiguration(TimeStampedModel):
    """Configurable GST tax rates and HSN/SAC codes for hospital items and services."""
    name = models.CharField(max_length=120, help_text="e.g. Healthcare Exemption, Medicine 5%, Supplies 12%")
    hsn_sac_code = models.CharField(max_length=20, default="999312", help_text="HSN or SAC code (e.g. 999312 for healthcare, 3004 for medicines)")
    rate = models.DecimalField(max_digits=5, decimal_places=2, default=ZERO, help_text="GST rate percentage (e.g. 0.00, 5.00, 12.00, 18.00)")
    tax_type = models.CharField(max_length=15, choices=TAX_TYPES, default="exempt")
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["tax_type", "rate", "name"]

    def __str__(self):
        return f"{self.name} (HSN/SAC: {self.hsn_sac_code} @ {self.rate}%)"


class ServiceCharge(TimeStampedModel):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=15, choices=CATEGORIES)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    tax_configuration = models.ForeignKey(TaxConfiguration, null=True, blank=True, on_delete=models.SET_NULL, related_name="services")
    hsn_sac_code = models.CharField(max_length=20, default="999312", blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.name} ({self.code}) - ₹{self.price}"


class Invoice(TimeStampedModel):
    invoice_number = models.CharField(max_length=32, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="invoices")
    invoice_type = models.CharField(max_length=25, choices=INVOICE_TYPES, default="opd")
    doctor = models.ForeignKey("doctors.Doctor", null=True, blank=True, on_delete=models.SET_NULL, related_name="invoices")
    department = models.ForeignKey("departments.Department", null=True, blank=True, on_delete=models.SET_NULL, related_name="invoices")
    admission = models.ForeignKey("admissions.Admission", null=True, blank=True, on_delete=models.PROTECT, related_name="invoices")
    opd_visit = models.ForeignKey("opd.OPDVisit", null=True, blank=True, on_delete=models.PROTECT, related_name="invoices")
    appointment = models.ForeignKey("appointments.Appointment", null=True, blank=True, on_delete=models.SET_NULL, related_name="invoices")
    status = models.CharField(max_length=20, choices=INVOICE_STATUS, default="draft")
    invoice_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField(default=timezone.localdate)
    place_of_supply = models.CharField(max_length=80, default="Maharashtra (27)")
    is_inter_state = models.BooleanField(default=False, help_text="True if billing inter-state patient (applies IGST instead of CGST+SGST)")

    # Financial breakdown
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO)
    discount_reason = models.CharField(max_length=200, blank=True)
    total_taxable_amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    total_cgst = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    total_sgst = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    total_igst = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    total_tax = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False, help_text="Legacy alias for total_tax")
    total_exempt_amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    round_off = models.DecimalField(max_digits=6, decimal_places=2, default=ZERO, editable=False)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    balance_due = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)

    # Hospital snapshot at time of billing
    hospital_name = models.CharField(max_length=200, default="YASOSAI MULTISPECIALITY HOSPITAL", blank=True)
    hospital_address = models.TextField(default="VIP Road, Near Shivaji Chowk, Nanded - 431602, Maharashtra, India", blank=True)
    hospital_gstin = models.CharField(max_length=20, default="", blank=True)

    notes = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["status"]), models.Index(fields=["created_at"]), models.Index(fields=["invoice_date"])]

    def save(self, *args, **kwargs):
        import datetime
        if isinstance(self.invoice_date, datetime.datetime):
            self.invoice_date = self.invoice_date.date()
        if isinstance(self.due_date, datetime.datetime):
            self.due_date = self.due_date.date()
        if not self.invoice_number:
            with transaction.atomic():
                self.invoice_number = f"INV{timezone.now().year}{Sequence.next('invoice'):06d}"
                hs = HospitalSettings.get_settings()
                if not self.hospital_name:
                    self.hospital_name = hs.name
                if not self.hospital_address:
                    self.hospital_address = hs.address
                if not self.hospital_gstin:
                    self.hospital_gstin = hs.gstin
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def recalculate(self):
        """
        Recomputes GST breakdown, totals, payments and status from items and payments.
        Uses exact Decimal arithmetic.
        """
        items = list(self.items.all())
        subtotal = ZERO
        total_taxable = ZERO
        total_cgst = ZERO
        total_sgst = ZERO
        total_igst = ZERO
        total_tax = ZERO
        total_exempt = ZERO

        for item in items:
            subtotal += item.line_total
            if item.tax_type in ("exempt", "zero_rated", "non_gst") or item.gst_rate == ZERO:
                total_exempt += item.taxable_amount
            else:
                total_taxable += item.taxable_amount
                total_cgst += item.cgst_amount
                total_sgst += item.sgst_amount
                total_igst += item.igst_amount
                total_tax += item.total_tax

        # Invoice-level discount (applied proportionally if items don't have separate discounts)
        inv_discount = self.discount_amount or ZERO
        gross_total = subtotal - inv_discount + total_tax
        if gross_total < ZERO:
            gross_total = ZERO

        # Round off to nearest rupee
        rounded_total = gross_total.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        round_off = (rounded_total - gross_total).quantize(Decimal("0.01"))

        # Payments & Refunds (only verified transactions affect balance)
        payments = self.payments.filter(payment_type="payment", verification_status="verified").aggregate(s=Sum("amount"))["s"] or ZERO
        refunds = self.payments.filter(payment_type="refund", verification_status="verified").aggregate(s=Sum("amount"))["s"] or ZERO
        paid_net = max(payments - refunds, ZERO)

        self.subtotal = subtotal.quantize(Decimal("0.01"))
        self.total_taxable_amount = total_taxable.quantize(Decimal("0.01"))
        self.total_cgst = total_cgst.quantize(Decimal("0.01"))
        self.total_sgst = total_sgst.quantize(Decimal("0.01"))
        self.total_igst = total_igst.quantize(Decimal("0.01"))
        self.total_tax = total_tax.quantize(Decimal("0.01"))
        self.tax_amount = self.total_tax
        self.total_exempt_amount = total_exempt.quantize(Decimal("0.01"))
        self.round_off = round_off
        self.total_amount = rounded_total.quantize(Decimal("0.01"))
        self.amount_paid = paid_net.quantize(Decimal("0.01"))
        self.balance_due = max(self.total_amount - self.amount_paid, ZERO).quantize(Decimal("0.01"))

        if self.status != "cancelled":
            if refunds > ZERO and self.amount_paid == ZERO and payments > ZERO:
                self.status = "refunded"
            elif self.total_amount > ZERO and self.balance_due == ZERO:
                self.status = "paid"
            elif self.amount_paid > ZERO:
                self.status = "partially_paid"
            elif self.status in ("paid", "partially_paid", "refunded"):
                self.status = "issued"

        super().save(update_fields=[
            "subtotal", "total_taxable_amount", "total_cgst", "total_sgst",
            "total_igst", "total_tax", "tax_amount", "total_exempt_amount",
            "round_off", "total_amount", "amount_paid", "balance_due",
            "status", "updated_at"
        ])

    def __str__(self):
        return f"{self.invoice_number} ({self.get_invoice_type_display()}) - ₹{self.total_amount}"


class InvoiceItem(TimeStampedModel):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="items")
    category = models.CharField(max_length=20, choices=CATEGORIES)
    description = models.CharField(max_length=255)
    hsn_sac = models.CharField(max_length=20, default="999312", blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO)
    taxable_amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)

    tax_type = models.CharField(max_length=15, choices=TAX_TYPES, default="exempt")
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=ZERO)
    cgst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=ZERO, editable=False)
    cgst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO, editable=False)
    sgst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=ZERO, editable=False)
    sgst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO, editable=False)
    igst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=ZERO, editable=False)
    igst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO, editable=False)
    total_tax = models.DecimalField(max_digits=10, decimal_places=2, default=ZERO, editable=False)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO, editable=False)

    source_type = models.CharField(max_length=30, blank=True)
    source_id = models.CharField(max_length=40, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["invoice", "source_type", "source_id"], condition=~models.Q(source_type=""), name="uniq_invoice_source"),
        ]

    def save(self, *args, **kwargs):
        # 1. Line Gross = Qty * Unit Price
        gross = (self.quantity * self.unit_price).quantize(Decimal("0.01"))
        self.line_total = gross

        # 2. Taxable Amount = Gross - Discount
        disc = (self.discount_amount or ZERO).quantize(Decimal("0.01"))
        taxable = max(gross - disc, ZERO)
        self.taxable_amount = taxable

        # 3. GST Calculation
        # Check if invoice is inter-state
        is_inter = getattr(self.invoice, "is_inter_state", False) if hasattr(self, "invoice") else False

        rate = (self.gst_rate or ZERO).quantize(Decimal("0.01"))
        if self.tax_type in ("exempt", "zero_rated", "non_gst") or rate == ZERO:
            self.cgst_rate = ZERO
            self.cgst_amount = ZERO
            self.sgst_rate = ZERO
            self.sgst_amount = ZERO
            self.igst_rate = ZERO
            self.igst_amount = ZERO
            self.total_tax = ZERO
        elif is_inter:
            # Inter-State: Only IGST
            self.cgst_rate = ZERO
            self.cgst_amount = ZERO
            self.sgst_rate = ZERO
            self.sgst_amount = ZERO
            self.igst_rate = rate
            self.igst_amount = (taxable * rate / ONE_HUNDRED).quantize(Decimal("0.01"))
            self.total_tax = self.igst_amount
        else:
            # Intra-State: Split into CGST + SGST (never IGST)
            half_rate = (rate / TWO).quantize(Decimal("0.01"))
            self.cgst_rate = half_rate
            self.cgst_amount = (taxable * half_rate / ONE_HUNDRED).quantize(Decimal("0.01"))
            self.sgst_rate = half_rate
            self.sgst_amount = (taxable * half_rate / ONE_HUNDRED).quantize(Decimal("0.01"))
            self.igst_rate = ZERO
            self.igst_amount = ZERO
            self.total_tax = (self.cgst_amount + self.sgst_amount).quantize(Decimal("0.01"))

        # Final item amount = taxable + total_tax
        self.amount = (self.taxable_amount + self.total_tax).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)
        if self.invoice_id:
            self.invoice.recalculate()

    def delete(self, *args, **kwargs):
        invoice = self.invoice
        result = super().delete(*args, **kwargs)
        if invoice:
            invoice.recalculate()
        return result

    def __str__(self):
        return f"{self.description} ({self.amount})"


class Payment(TimeStampedModel):
    receipt_number = models.CharField(max_length=32, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="payments")
    invoice = models.ForeignKey(Invoice, null=True, blank=True, on_delete=models.PROTECT, related_name="payments")
    payment_type = models.CharField(max_length=15, choices=PAYMENT_TYPES, default="payment")
    method = models.CharField(max_length=25, choices=PAYMENT_METHODS)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reference = models.CharField(max_length=120, blank=True, help_text="UPI ref / UTR / Card last-4 / Cheque No / TPA Approval No")
    bank_name = models.CharField(max_length=100, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    verification_status = models.CharField(max_length=24, choices=PAYMENT_VERIFICATION, default="verified")
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    verified_at = models.DateTimeField(null=True, blank=True)
    idempotency_key = models.CharField(max_length=64, blank=True, default="")
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    paid_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-paid_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="payment_amount_positive"),
            models.UniqueConstraint(fields=["idempotency_key"], condition=~models.Q(idempotency_key=""), name="uniq_payment_idempotency_key"),
        ]

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            with transaction.atomic():
                prefix = "RCP" if self.payment_type != "refund" else "RFD"
                self.receipt_number = f"{prefix}{timezone.now().year}{Sequence.next('receipt'):06d}"
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)
        if self.invoice_id:
            self.invoice.recalculate()

    def delete(self, *args, **kwargs):
        invoice = self.invoice
        result = super().delete(*args, **kwargs)
        if invoice:
            invoice.recalculate()
        return result

    def __str__(self):
        return f"{self.receipt_number} - ₹{self.amount} ({self.get_method_display()})"


class CreditNote(TimeStampedModel):
    """Credit Note issued against an invoice for returns, billing corrections, or fee waivers."""
    credit_note_number = models.CharField(max_length=32, unique=True, editable=False)
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="credit_notes")
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="credit_notes")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.CharField(max_length=255)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.credit_note_number:
            with transaction.atomic():
                self.credit_note_number = f"CN{timezone.now().year}{Sequence.next('credit_note'):06d}"
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.credit_note_number} - ₹{self.amount} for {self.invoice.invoice_number}"


class InsuranceCompany(TimeStampedModel):
    PAYER_TYPES = [
        ("insurance", "Health Insurance"),
        ("tpa", "TPA"),
        ("corporate", "Corporate / Employer"),
    ]
    name = models.CharField(max_length=160, unique=True)
    code = models.CharField(max_length=30, unique=True)
    payer_type = models.CharField(max_length=20, choices=PAYER_TYPES, default="insurance")
    contact_person = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "insurance companies"

    def __str__(self):
        return f"{self.name} ({self.code})"


class InsuranceClaim(TimeStampedModel):
    STATUS = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("under_review", "Under Review"),
        ("approved", "Approved"),
        ("partially_approved", "Partially Approved"),
        ("rejected", "Rejected"),
        ("settled", "Settled"),
    ]
    claim_number = models.CharField(max_length=32, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="insurance_claims")
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="insurance_claims")
    insurance_company = models.ForeignKey(InsuranceCompany, on_delete=models.PROTECT, related_name="claims")
    policy_number = models.CharField(max_length=80)
    policy_holder_name = models.CharField(max_length=140, blank=True)
    claim_amount = models.DecimalField(max_digits=12, decimal_places=2)
    approved_amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO)
    settled_amount = models.DecimalField(max_digits=12, decimal_places=2, default=ZERO)
    status = models.CharField(max_length=24, choices=STATUS, default="draft")
    documents_reference = models.CharField(max_length=255, blank=True)
    remarks = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    settled_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.claim_number:
            with transaction.atomic():
                self.claim_number = f"CLM{timezone.now().year}{Sequence.next('insurance_claim'):06d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.claim_number} ({self.status}) — ₹{self.claim_amount}"


class RefundRequest(TimeStampedModel):
    STATUS = [
        ("requested", "Requested"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("processed", "Processed"),
    ]
    refund_number = models.CharField(max_length=32, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="refund_requests")
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="refund_requests")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=25, choices=PAYMENT_METHODS, default="bank_transfer")
    reason = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS, default="requested")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)
    processed_payment = models.OneToOneField(Payment, null=True, blank=True, on_delete=models.SET_NULL, related_name="refund_request")
    review_notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.refund_number:
            with transaction.atomic():
                self.refund_number = f"RFR{timezone.now().year}{Sequence.next('refund_request'):06d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.refund_number} ({self.status}) — ₹{self.amount}"
