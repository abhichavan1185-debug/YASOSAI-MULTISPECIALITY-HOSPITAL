from decimal import Decimal, ROUND_HALF_UP
from math import ceil

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers

from accounts.roles import Role
from .models import (
    CreditNote,
    HospitalSettings,
    InsuranceClaim,
    Invoice,
    InvoiceItem,
    Payment,
    RefundRequest,
    TaxConfiguration,
)

ZERO = Decimal("0.00")
ONE_HUNDRED = Decimal("100.00")
TWO = Decimal("2.00")


class BillingService:
    # ==========================================
    # 1. VALIDATION
    # ==========================================
    @staticmethod
    def validate_invoice(attrs, instance=None):
        for f in ("discount_amount", "tax_amount"):
            if attrs.get(f) is not None and attrs[f] < 0:
                raise serializers.ValidationError({f: "Cannot be negative."})
        if instance is not None and instance.status in ("cancelled", "refunded"):
            raise serializers.ValidationError("A cancelled or refunded invoice cannot be modified.")
        if instance is not None and attrs.get("discount_amount") is not None:
            if attrs["discount_amount"] > instance.subtotal + instance.total_tax:
                raise serializers.ValidationError({"discount_amount": "Discount cannot exceed invoice gross total."})

    @staticmethod
    def validate_item(attrs, instance=None):
        invoice = attrs.get("invoice") or (instance.invoice if instance else None)
        if invoice and invoice.status in ("cancelled", "paid", "refunded"):
            raise serializers.ValidationError(f"Items cannot be changed on a {invoice.status} invoice.")
        qty = attrs.get("quantity", instance.quantity if instance else None)
        unit_price = attrs.get("unit_price", instance.unit_price if instance else None)
        disc = attrs.get("discount_amount", instance.discount_amount if instance else ZERO)
        if qty is not None and qty <= 0:
            raise serializers.ValidationError({"quantity": "Quantity must be positive."})
        if unit_price is not None and unit_price < 0:
            raise serializers.ValidationError({"unit_price": "Price cannot be negative."})
        if disc is not None and disc < 0:
            raise serializers.ValidationError({"discount_amount": "Discount cannot be negative."})
        if qty is not None and unit_price is not None and disc is not None:
            if disc > (qty * unit_price):
                raise serializers.ValidationError({"discount_amount": "Line discount cannot exceed line gross amount."})

    @staticmethod
    def _check_amount(ptype, amount, invoice):
        if invoice.status == "cancelled":
            raise serializers.ValidationError("This invoice is cancelled.")
        if ptype == "payment" and amount > invoice.balance_due:
            raise serializers.ValidationError(
                {"amount": f"Amount exceeds the outstanding balance of ₹{invoice.balance_due}."}
            )
        if ptype == "refund" and amount > invoice.amount_paid:
            raise serializers.ValidationError(
                {"amount": f"Refund exceeds the total amount paid (₹{invoice.amount_paid})."}
            )

    @classmethod
    def validate_payment(cls, attrs, instance=None):
        if instance is not None:
            raise serializers.ValidationError("Payments cannot be edited. Record a refund or adjustment instead.")
        ptype = attrs.get("payment_type", "payment")
        invoice = attrs.get("invoice")
        if attrs.get("amount") is not None and attrs["amount"] <= 0:
            raise serializers.ValidationError({"amount": "Payment amount must be positive."})
        if attrs.get("method") == "advance_adjustment":
            raise serializers.ValidationError({"method": "Use the 'apply advance' action for advance adjustments."})

        idem = (attrs.get("idempotency_key") or "").strip()
        if idem and Payment.objects.filter(idempotency_key=idem).exists():
            raise serializers.ValidationError({"idempotency_key": "Duplicate payment request detected (already processed)."})

        if ptype == "advance":
            if invoice is not None:
                raise serializers.ValidationError({"invoice": "An advance deposit is not tied to a specific invoice."})
            return

        if invoice is None:
            raise serializers.ValidationError({"invoice": "An invoice is required for payments and refunds."})
        if invoice.patient_id != attrs["patient"].pk:
            raise serializers.ValidationError({"patient": "Patient does not match the invoice patient."})

        ref = (attrs.get("reference") or "").strip()
        if ref and ptype == "payment" and Payment.objects.filter(
            invoice=invoice, payment_type="payment", method=attrs.get("method"), amount=attrs.get("amount"), reference=ref
        ).exists():
            raise serializers.ValidationError({"reference": "A payment with the same invoice, amount, method, and reference already exists."})

        cls._check_amount(ptype, attrs["amount"], invoice)

    # ==========================================
    # 2. CRUD & RECORDING
    # ==========================================
    @classmethod
    def record_payment(cls, serializer, user):
        data = serializer.validated_data
        vstatus = data.get("verification_status", "verified")
        with transaction.atomic():
            idem = (data.get("idempotency_key") or "").strip()
            if idem and Payment.objects.select_for_update().filter(idempotency_key=idem).exists():
                raise serializers.ValidationError({"idempotency_key": "Duplicate payment submission blocked."})

            invoice = data.get("invoice")
            if invoice is not None:
                invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
                cls._check_amount(data.get("payment_type", "payment"), data["amount"], invoice)
                if invoice.status == "draft" and vstatus == "verified":
                    invoice.status = "issued"
                    invoice.save(update_fields=["status", "updated_at"])

            extra = {"received_by": user, "verification_status": vstatus}
            if vstatus == "verified":
                extra["verified_by"] = user
                extra["verified_at"] = timezone.now()
            return serializer.save(**extra)

    @classmethod
    @transaction.atomic
    def verify_payment(cls, payment, status_value, user, reference=None):
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if status_value not in ("verified", "failed"):
            raise serializers.ValidationError({"verification_status": "Status must be 'verified' or 'failed'."})
        if payment.verification_status == status_value:
            raise serializers.ValidationError(f"Payment is already marked '{status_value}'.")
        if status_value == "verified" and payment.invoice_id:
            inv = Invoice.objects.select_for_update().get(pk=payment.invoice_id)
            cls._check_amount(payment.payment_type, payment.amount, inv)
        payment.verification_status = status_value
        payment.verified_by = user
        payment.verified_at = timezone.now()
        if reference:
            payment.reference = reference[:120]
        payment.save()
        return payment

    @staticmethod
    def add_item(serializer):
        return serializer.save()

    @classmethod
    @transaction.atomic
    def add_catalogue_item(cls, invoice, service_charge, quantity, discount_amount=ZERO):
        invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
        if invoice.status in ("cancelled", "paid", "refunded"):
            raise serializers.ValidationError(f"Items cannot be added to a {invoice.status} invoice.")
        if not service_charge.is_active:
            raise serializers.ValidationError("Selected service charge is inactive.")
        qty = Decimal(str(quantity))
        disc = Decimal(str(discount_amount or 0))
        if qty <= 0:
            raise serializers.ValidationError({"quantity": "Quantity must be positive."})
        if disc < 0 or disc > (qty * service_charge.price):
            raise serializers.ValidationError({"discount_amount": "Invalid line discount."})

        tc = service_charge.tax_configuration
        hsn = (tc.hsn_sac_code if tc else None) or service_charge.hsn_sac_code or "999312"
        tax_type = tc.tax_type if tc else "exempt"
        gst_rate = tc.rate if tc else ZERO

        return InvoiceItem.objects.create(
            invoice=invoice,
            category=service_charge.category,
            description=service_charge.name,
            hsn_sac=hsn,
            quantity=qty,
            unit_price=service_charge.price,
            discount_amount=disc,
            tax_type=tax_type,
            gst_rate=gst_rate,
        )

    @staticmethod
    def update_item(serializer):
        return serializer.save()

    @staticmethod
    def update_invoice(serializer):
        invoice = serializer.save()
        invoice.recalculate()
        return invoice

    # ==========================================
    # 3. INVOICE LIFECYCLE
    # ==========================================
    @staticmethod
    def issue(invoice):
        if invoice.status != "draft":
            raise serializers.ValidationError("Only draft invoices can be issued.")
        if not invoice.items.exists():
            raise serializers.ValidationError("Add at least one item before issuing the invoice.")
        invoice.status = "issued"
        invoice.save(update_fields=["status", "updated_at"])
        invoice.recalculate()
        return invoice

    @staticmethod
    def cancel(invoice, reason=""):
        if invoice.amount_paid > ZERO:
            raise serializers.ValidationError("Please refund all payments before cancelling this invoice.")
        invoice.status = "cancelled"
        invoice.notes = (invoice.notes + f" [Cancelled: {reason}]").strip()[:255]
        invoice.save(update_fields=["status", "notes", "updated_at"])
        return invoice

    # ==========================================
    # 4. ADVANCES & CREDIT NOTES
    # ==========================================
    @staticmethod
    def advance_balance(patient):
        deposits = Payment.objects.filter(patient=patient, payment_type="advance", verification_status="verified").aggregate(s=Sum("amount"))["s"] or ZERO
        used = Payment.objects.filter(patient=patient, payment_type="payment", method="advance_adjustment", verification_status="verified").aggregate(s=Sum("amount"))["s"] or ZERO
        refunds = Payment.objects.filter(patient=patient, payment_type="refund", invoice__isnull=True, verification_status="verified").aggregate(s=Sum("amount"))["s"] or ZERO
        return max(deposits - used - refunds, ZERO)

    @classmethod
    def apply_advance(cls, invoice, amount, user):
        with transaction.atomic():
            invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
            amount = Decimal(str(amount))
            if amount <= 0:
                raise serializers.ValidationError({"amount": "Amount must be positive."})
            available = cls.advance_balance(invoice.patient)
            if amount > available:
                raise serializers.ValidationError({"amount": f"Amount exceeds the patient's available advance of ₹{available}."})
            cls._check_amount("payment", amount, invoice)
            return Payment.objects.create(
                patient=invoice.patient,
                invoice=invoice,
                payment_type="payment",
                method="advance_adjustment",
                amount=amount,
                verification_status="verified",
                verified_by=user,
                verified_at=timezone.now(),
                notes=f"Adjusted from advance deposit against {invoice.invoice_number}",
                received_by=user,
            )

    @classmethod
    def issue_credit_note(cls, invoice, amount, reason, user):
        with transaction.atomic():
            invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
            amount = Decimal(str(amount))
            if amount <= 0:
                raise serializers.ValidationError({"amount": "Credit note amount must be positive."})
            if amount > invoice.total_amount:
                raise serializers.ValidationError({"amount": f"Credit note exceeds the invoice total of ₹{invoice.total_amount}."})

            cn = CreditNote.objects.create(
                invoice=invoice,
                patient=invoice.patient,
                amount=amount,
                reason=reason[:255],
                created_by=user,
            )
            invoice.discount_amount = (invoice.discount_amount or ZERO) + amount
            invoice.discount_reason = (invoice.discount_reason + f" [CN: {cn.credit_note_number}]").strip()[:200]
            invoice.save(update_fields=["discount_amount", "discount_reason", "updated_at"])
            invoice.recalculate()
            return cn

    # ==========================================
    # 5. CHARGE CAPTURE HELPER & GST RESOLUTION
    # ==========================================
    @staticmethod
    def _resolve_tax(category, custom_tax_type=None, custom_gst_rate=None, hsn_sac=None):
        if custom_tax_type is not None and custom_gst_rate is not None:
            return hsn_sac or "999312", custom_tax_type, Decimal(str(custom_gst_rate))

        if category in ("consultation", "nursing", "procedure", "emergency", "surgery", "icu", "laboratory", "radiology"):
            return "999312", "exempt", ZERO
        elif category == "pharmacy":
            return "3004", "taxable", Decimal("12.00")
        elif category == "room":
            return "999311", "exempt", ZERO
        else:
            return "999312", "exempt", ZERO

    @classmethod
    def _upsert(
        cls,
        invoice,
        category,
        description,
        quantity,
        unit_price,
        source_type,
        source_id,
        hsn_sac=None,
        tax_type=None,
        gst_rate=None,
        discount_amount=ZERO,
    ):
        hsn, t_type, rate = cls._resolve_tax(category, tax_type, gst_rate, hsn_sac)

        item = InvoiceItem.objects.filter(invoice=invoice, source_type=source_type, source_id=str(source_id)).first()
        if item is None:
            return InvoiceItem.objects.create(
                invoice=invoice,
                category=category,
                description=description[:255],
                quantity=quantity,
                unit_price=unit_price,
                hsn_sac=hsn,
                tax_type=t_type,
                gst_rate=rate,
                discount_amount=discount_amount,
                source_type=source_type,
                source_id=str(source_id),
            )

        if (item.quantity, item.unit_price, item.description, item.hsn_sac, item.tax_type, item.gst_rate) != (
            quantity, unit_price, description[:255], hsn, t_type, rate
        ):
            item.quantity = quantity
            item.unit_price = unit_price
            item.description = description[:255]
            item.hsn_sac = hsn
            item.tax_type = t_type
            item.gst_rate = rate
            item.discount_amount = discount_amount
            item.save()
        return item

    @staticmethod
    def _open_invoice(patient, invoice_type, user, admission=None, visit=None, appointment=None, doctor=None, department=None):
        qs = Invoice.objects.exclude(status="cancelled").filter(patient=patient, invoice_type=invoice_type)
        if admission is not None:
            qs = qs.filter(admission=admission)
            inv = qs.exclude(status="draft").first() or qs.first()
            if inv is None:
                inv = Invoice.objects.create(
                    patient=patient,
                    invoice_type=invoice_type,
                    admission=admission,
                    opd_visit=visit,
                    appointment=appointment or (visit.appointment if visit else None),
                    doctor=doctor or (visit.doctor if visit else (admission.attending_doctor if admission else (appointment.doctor if appointment else None))),
                    department=department or (visit.department if visit else (admission.department if admission else (appointment.department if appointment else None))),
                    created_by=user,
                    status="issued",
                )
            return inv
        elif visit is not None:
            qs = qs.filter(opd_visit=visit)
        elif appointment is not None:
            qs = qs.filter(appointment=appointment)
        else:
            qs = qs.filter(status__in=["draft", "issued"])

        inv = qs.first()
        if inv is None:
            inv = Invoice.objects.create(
                patient=patient,
                invoice_type=invoice_type,
                admission=admission,
                opd_visit=visit,
                appointment=appointment or (visit.appointment if visit else None),
                doctor=doctor or (visit.doctor if visit else (admission.attending_doctor if admission else (appointment.doctor if appointment else None))),
                department=department or (visit.department if visit else (admission.department if admission else (appointment.department if appointment else None))),
                created_by=user,
                status="issued",
            )
        return inv

    # ==========================================
    # 6. AUTOMATIC BILLING INTEGRATIONS
    # ==========================================
    @classmethod
    def _capture_orders(cls, invoice, *, admission=None, visit=None):
        from laboratory.models import LabOrderItem
        from radiology.models import RadiologyOrder

        lab = LabOrderItem.objects.exclude(order__status="cancelled").select_related("test")
        rad = RadiologyOrder.objects.exclude(status="cancelled").select_related("study")
        if admission is not None:
            lab, rad = lab.filter(order__admission=admission), rad.filter(admission=admission)
        else:
            lab, rad = lab.filter(order__opd_visit=visit), rad.filter(opd_visit=visit)

        for li in lab:
            cls._upsert(invoice, "laboratory", f"Lab Investigation: {li.test.name}", Decimal("1"), li.price, "lab_item", li.pk, hsn_sac="999312", tax_type="exempt", gst_rate=ZERO)
        for r in rad:
            cls._upsert(invoice, "radiology", f"Radiology / Scan: {r.study.name}", Decimal("1"), r.price, "radiology", r.pk, hsn_sac="999312", tax_type="exempt", gst_rate=ZERO)

    @classmethod
    def generate_opd_invoice(cls, visit, user):
        with transaction.atomic():
            inv = cls._open_invoice(
                visit.patient, "opd", user, visit=visit, appointment=visit.appointment, doctor=visit.doctor, department=visit.department
            )
            fee = visit.doctor.follow_up_fee if visit.is_follow_up and visit.doctor.follow_up_fee else visit.doctor.consultation_fee
            if fee and fee > 0:
                cls._upsert(
                    inv,
                    "consultation",
                    f"OPD Consultation — Dr. {visit.doctor.user.get_full_name()} ({visit.department.name})",
                    Decimal("1"),
                    fee,
                    "consultation",
                    f"visit:{visit.pk}",
                    hsn_sac="999312",
                    tax_type="exempt",
                    gst_rate=ZERO,
                )
            cls._capture_orders(inv, visit=visit)
            inv.refresh_from_db()
            inv.recalculate()
        return inv

    @staticmethod
    def _billable_days(start_dt, end_dt, rule):
        if rule == "calendar_days":
            return max(1, (end_dt.date() - start_dt.date()).days + 1)
        return max(1, ceil((end_dt - start_dt).total_seconds() / 86400))

    @classmethod
    def generate_ipd_invoice(cls, admission, user):
        """
        Generates or updates an IPD admission bill with room, nursing, doctor visits, labs, OT and radiology.
        Each BedHistory segment uses its exact bed rate & assigned->released duration, so bed transfers
        never duplicate or overwrite prior ward stay charges.
        """
        with transaction.atomic():
            inv = cls._open_invoice(admission.patient, "ipd", user, admission=admission, doctor=admission.attending_doctor, department=admission.department)
            if inv.status == "paid":
                return inv
            now = timezone.now()
            rule = HospitalSettings.get_settings().bed_billing_rule

            for h in admission.bed_history.select_related("bed__ward"):
                end_dt = h.released_at or admission.discharged_at or now
                days = cls._billable_days(h.assigned_at, end_dt, rule)
                is_icu = h.bed.ward.ward_type == "icu"
                room_rate = h.bed.daily_charge
                tax_type, gst_rate = ("taxable", Decimal("5.00")) if (room_rate > 5000 and not is_icu) else ("exempt", ZERO)

                if room_rate > 0:
                    cls._upsert(
                        inv,
                        "icu" if is_icu else "room",
                        f"Bed Accommodation: {h.bed.bed_number} ({h.bed.ward.name}) × {days} day(s)",
                        Decimal(days),
                        room_rate,
                        "room",
                        f"history:{h.pk}",
                        hsn_sac="999311",
                        tax_type=tax_type,
                        gst_rate=gst_rate,
                    )
                if h.bed.nursing_charge_per_day > 0:
                    cls._upsert(
                        inv,
                        "nursing",
                        f"Inpatient Nursing Care ({h.bed.bed_number}) × {days} day(s)",
                        Decimal(days),
                        h.bed.nursing_charge_per_day,
                        "nursing",
                        f"history:{h.pk}",
                        hsn_sac="999312",
                        tax_type="exempt",
                        gst_rate=ZERO,
                    )

            fee = admission.attending_doctor.consultation_fee
            if fee and fee > 0:
                cls._upsert(
                    inv,
                    "consultation",
                    f"Inpatient Physician Care — Dr. {admission.attending_doctor.user.get_full_name()}",
                    Decimal("1"),
                    fee,
                    "consultation",
                    f"admission:{admission.pk}",
                    hsn_sac="999312",
                    tax_type="exempt",
                    gst_rate=ZERO,
                )

            from operation_theatre.models import Surgery
            surgeries = Surgery.objects.filter(admission=admission).exclude(status="cancelled").select_related("surgeon__user")
            for surg in surgeries:
                surgeon_name = surg.surgeon.user.get_full_name() if surg.surgeon else "Surgeon"
                cls._upsert(
                    inv,
                    "procedure",
                    f"Surgery / Procedure: {surg.procedure_name} (Lead: Dr. {surgeon_name})",
                    Decimal("1"),
                    Decimal("5000.00"),
                    "surgery",
                    f"surgery:{surg.pk}",
                    hsn_sac="999312",
                    tax_type="exempt",
                    gst_rate=ZERO,
                )

            cls._capture_orders(inv, admission=admission)

            inv.refresh_from_db()
            inv.recalculate()
        return inv

    @classmethod
    def attach_dispense(cls, dispense, user):
        if dispense.admission_id:
            inv = cls._open_invoice(dispense.patient, "ipd", user, admission=dispense.admission)
        elif dispense.prescription_id and dispense.prescription.opd_visit_id:
            inv = cls._open_invoice(dispense.patient, "opd", user, visit=dispense.prescription.opd_visit)
        else:
            inv = cls._open_invoice(dispense.patient, "pharmacy", user)

        for di in dispense.items.select_related("medicine"):
            cls._upsert(
                inv,
                "pharmacy",
                f"{di.medicine.brand_name} ({di.medicine.generic_name}) × {di.quantity}",
                Decimal(di.quantity),
                di.unit_price,
                "dispense_item",
                di.pk,
                hsn_sac="3004",
                tax_type="exempt",
                gst_rate=ZERO,
            )
        inv.refresh_from_db()
        inv.recalculate()
        return inv

    @classmethod
    def attach_return(cls, ret, user):
        di = ret.dispense_item
        invoice_item = InvoiceItem.objects.filter(source_type="dispense_item", source_id=str(di.pk)).select_related("invoice").first()
        if invoice_item is None or invoice_item.invoice.status == "cancelled":
            return None
        InvoiceItem.objects.create(
            invoice=invoice_item.invoice,
            category="pharmacy",
            description=f"Pharmacy Return: {di.medicine.brand_name} × {ret.quantity}",
            quantity=Decimal(-ret.quantity),
            unit_price=di.unit_price,
            hsn_sac="3004",
            tax_type="exempt",
            gst_rate=ZERO,
            source_type="pharmacy_return",
            source_id=str(ret.pk),
        )
        invoice_item.invoice.recalculate()
        return invoice_item.invoice

    @classmethod
    def generate_discharge_invoice(cls, admission, user):
        inv = cls.generate_ipd_invoice(admission, user)
        inv.invoice_type = "discharge"
        inv.save(update_fields=["invoice_type", "updated_at"])
        inv.recalculate()
        return inv


class InsuranceClaimService:
    """Authorized workflow transitions for insurance & corporate claims."""

    @staticmethod
    def validate(attrs, instance=None):
        invoice = attrs.get("invoice") or (instance.invoice if instance else None)
        patient = attrs.get("patient") or (instance.patient if instance else None)
        claim_amt = attrs.get("claim_amount") if "claim_amount" in attrs else (instance.claim_amount if instance else None)
        if invoice and patient and invoice.patient_id != patient.pk:
            raise serializers.ValidationError({"patient": "Patient must match the invoice patient."})
        if invoice and invoice.status == "cancelled":
            raise serializers.ValidationError({"invoice": "Cannot file a claim on a cancelled invoice."})
        if claim_amt is not None and claim_amt <= 0:
            raise serializers.ValidationError({"claim_amount": "Claim amount must be positive."})
        if invoice and claim_amt is not None and invoice.total_amount > ZERO and claim_amt > invoice.total_amount:
            raise serializers.ValidationError({"claim_amount": f"Claim amount cannot exceed invoice total of ₹{invoice.total_amount}."})

    @classmethod
    @transaction.atomic
    def submit(cls, claim, user):
        claim = InsuranceClaim.objects.select_for_update().get(pk=claim.pk)
        if claim.status != "draft":
            raise serializers.ValidationError("Only draft claims can be submitted.")
        if claim.claim_amount <= 0 or claim.claim_amount > claim.invoice.total_amount:
            raise serializers.ValidationError("Claim amount must be positive and within the invoice total.")
        claim.status = "submitted"
        claim.submitted_at = timezone.now()
        claim.save(update_fields=["status", "submitted_at", "updated_at"])
        return claim

    @classmethod
    @transaction.atomic
    def review(cls, claim, user):
        claim = InsuranceClaim.objects.select_for_update().get(pk=claim.pk)
        if claim.status != "submitted":
            raise serializers.ValidationError("Only submitted claims can be moved to review.")
        claim.status = "under_review"
        claim.reviewed_by = user
        claim.reviewed_at = timezone.now()
        claim.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
        return claim

    @classmethod
    @transaction.atomic
    def approve(cls, claim, approved_amount, remarks, user):
        claim = InsuranceClaim.objects.select_for_update().get(pk=claim.pk)
        if claim.status not in ("submitted", "under_review"):
            raise serializers.ValidationError("Claim must be submitted or under review before approval.")
        amt = Decimal(str(approved_amount))
        if amt <= 0 or amt > claim.claim_amount:
            raise serializers.ValidationError({"approved_amount": f"Approved amount must be between ₹0.01 and ₹{claim.claim_amount}."})
        claim.approved_amount = amt
        claim.status = "approved" if amt == claim.claim_amount else "partially_approved"
        claim.reviewed_by = user
        claim.reviewed_at = timezone.now()
        if remarks:
            claim.remarks = remarks
        claim.save(update_fields=["approved_amount", "status", "reviewed_by", "reviewed_at", "remarks", "updated_at"])
        return claim

    @classmethod
    @transaction.atomic
    def reject(cls, claim, remarks, user):
        claim = InsuranceClaim.objects.select_for_update().get(pk=claim.pk)
        if claim.status not in ("submitted", "under_review"):
            raise serializers.ValidationError("Only submitted or under-review claims can be rejected.")
        if not (remarks or "").strip():
            raise serializers.ValidationError({"remarks": "A rejection reason is required."})
        claim.status = "rejected"
        claim.approved_amount = ZERO
        claim.reviewed_by = user
        claim.reviewed_at = timezone.now()
        claim.remarks = remarks.strip()
        claim.save(update_fields=["status", "approved_amount", "reviewed_by", "reviewed_at", "remarks", "updated_at"])
        return claim

    @classmethod
    @transaction.atomic
    def settle(cls, claim, settled_amount, reference, user):
        claim = InsuranceClaim.objects.select_for_update().get(pk=claim.pk)
        if claim.status not in ("approved", "partially_approved"):
            raise serializers.ValidationError("Only approved claims can be settled.")
        inv = Invoice.objects.select_for_update().get(pk=claim.invoice_id)
        amt = Decimal(str(settled_amount))
        if amt <= 0:
            raise serializers.ValidationError({"settled_amount": "Settled amount must be positive."})
        if amt > claim.approved_amount:
            raise serializers.ValidationError({"settled_amount": f"Cannot settle more than approved amount (₹{claim.approved_amount})."})
        if amt > inv.balance_due:
            raise serializers.ValidationError({"settled_amount": f"Cannot settle more than invoice balance due (₹{inv.balance_due})."})

        Payment.objects.create(
            patient=claim.patient,
            invoice=inv,
            payment_type="payment",
            method="insurance",
            amount=amt,
            reference=(reference or claim.claim_number)[:120],
            verification_status="verified",
            verified_by=user,
            verified_at=timezone.now(),
            notes=f"Insurance settlement for {claim.claim_number} ({claim.insurance_company.name})",
            received_by=user,
        )
        claim.settled_amount = amt
        claim.status = "settled"
        claim.settled_at = timezone.now()
        claim.save(update_fields=["settled_amount", "status", "settled_at", "updated_at"])
        return claim


class RefundService:
    """Authorized refund request, approval, and duplicate-safe payout."""

    @staticmethod
    def validate_request(attrs, instance=None):
        if instance is not None:
            raise serializers.ValidationError("Refund requests cannot be edited after creation; use approve or reject.")
        invoice = attrs.get("invoice")
        patient = attrs.get("patient")
        amount = attrs.get("amount")
        if invoice is None or patient is None:
            raise serializers.ValidationError("Patient and invoice are required.")
        if invoice.patient_id != patient.pk:
            raise serializers.ValidationError({"patient": "Patient does not match invoice patient."})
        if amount is None or amount <= 0:
            raise serializers.ValidationError({"amount": "Refund amount must be positive."})
        pending_sum = RefundRequest.objects.filter(invoice=invoice, status__in=["requested", "approved"]).aggregate(s=Sum("amount"))["s"] or ZERO
        available = max(invoice.amount_paid - pending_sum, ZERO)
        if amount > available:
            raise serializers.ValidationError({"amount": f"Refund exceeds refundable paid balance of ₹{available}."})

    @classmethod
    @transaction.atomic
    def approve_and_process(cls, req, user, notes=""):
        req = RefundRequest.objects.select_for_update().get(pk=req.pk)
        if req.status != "requested":
            raise serializers.ValidationError(f"Refund request is already '{req.status}'.")
        if req.processed_payment_id is not None:
            raise serializers.ValidationError("Refund has already been processed.")

        inv = Invoice.objects.select_for_update().get(pk=req.invoice_id)
        if req.amount > inv.amount_paid:
            raise serializers.ValidationError(f"Refund amount exceeds current paid amount (₹{inv.amount_paid}).")

        payment = Payment.objects.create(
            patient=req.patient,
            invoice=inv,
            payment_type="refund",
            method=req.method,
            amount=req.amount,
            reference=req.refund_number,
            verification_status="verified",
            verified_by=user,
            verified_at=timezone.now(),
            notes=f"Approved refund {req.refund_number}: {req.reason}"[:255],
            received_by=user,
        )
        req.status = "processed"
        req.approved_by = user
        req.approved_at = timezone.now()
        req.processed_payment = payment
        if notes:
            req.review_notes = notes[:255]
        req.save(update_fields=["status", "approved_by", "approved_at", "processed_payment", "review_notes", "updated_at"])
        return req

    @classmethod
    @transaction.atomic
    def reject(cls, req, user, notes=""):
        req = RefundRequest.objects.select_for_update().get(pk=req.pk)
        if req.status != "requested":
            raise serializers.ValidationError(f"Refund request is already '{req.status}'.")
        if not (notes or "").strip():
            raise serializers.ValidationError({"review_notes": "A rejection reason is required."})
        req.status = "rejected"
        req.approved_by = user
        req.approved_at = timezone.now()
        req.review_notes = notes.strip()[:255]
        req.save(update_fields=["status", "approved_by", "approved_at", "review_notes", "updated_at"])
        return req
