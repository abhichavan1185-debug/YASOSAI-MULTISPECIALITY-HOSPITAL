from decimal import Decimal

from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone
from rest_framework import serializers

from patients.models import Allergy

from .models import Dispense, DispenseItem, Medicine, MedicineBatch, MedicineReturn, Prescription, PrescriptionItem


class PharmacyService:
    @staticmethod
    def validate_item(attrs, instance=None):
        if attrs.get("quantity") is not None and attrs["quantity"] < 1:
            raise serializers.ValidationError({"quantity": "Quantity must be at least 1."})

    @staticmethod
    def allergy_conflicts(patient, medicines):
        allergens = [(a.allergen.lower(), a.allergen) for a in Allergy.objects.filter(patient=patient)]
        hits = []
        for m in medicines:
            names = f"{m.generic_name} {m.brand_name}".lower()
            for low, original in allergens:
                if low and low in names:
                    hits.append(f"{m.brand_name} ({m.generic_name}) may conflict with recorded allergy: {original}")
        return hits

    @classmethod
    def issue_prescription(cls, *, patient, doctor, items, user, opd_visit=None, admission=None, notes="", override_allergy=False):
        if not items:
            raise serializers.ValidationError({"items": "Add at least one medicine."})
        meds = {m.pk: m for m in Medicine.objects.filter(pk__in=[i.get("medicine") for i in items], is_active=True)}
        for i in items:
            if i.get("medicine") not in meds:
                raise serializers.ValidationError({"items": "Unknown or inactive medicine."})
            if int(i.get("quantity") or 0) < 1:
                raise serializers.ValidationError({"items": "Each item needs a quantity of at least 1."})
        warnings = cls.allergy_conflicts(patient, meds.values())
        if warnings and not override_allergy:
            raise serializers.ValidationError({"allergy_warnings": warnings,
                                               "detail": "Allergy conflict detected. Resubmit with override_allergy=true after clinical review."})
        with transaction.atomic():
            rx = Prescription.objects.create(patient=patient, doctor=doctor, opd_visit=opd_visit, admission=admission, notes=notes)
            PrescriptionItem.objects.bulk_create([
                PrescriptionItem(prescription=rx, medicine=meds[i["medicine"]], dosage=i.get("dosage", ""), frequency=i.get("frequency", ""),
                                 duration_days=int(i.get("duration_days") or 1), quantity=int(i["quantity"]), instructions=i.get("instructions", ""))
                for i in items])
        return rx, warnings

    @staticmethod
    def stock_available(medicine):
        return (MedicineBatch.objects.filter(medicine=medicine, expiry_date__gt=timezone.localdate())
                .aggregate(s=Sum("quantity_available"))["s"] or 0)

    @classmethod
    def _allocate(cls, medicine, quantity):
        """First-expiry-first-out allocation across non-expired batches (rows locked)."""
        batches = (MedicineBatch.objects.select_for_update()
                   .filter(medicine=medicine, expiry_date__gt=timezone.localdate(), quantity_available__gt=0).order_by("expiry_date", "id"))
        remaining, picks = quantity, []
        for b in batches:
            take = min(b.quantity_available, remaining)
            picks.append((b, take))
            remaining -= take
            if remaining == 0:
                break
        if remaining:
            raise serializers.ValidationError(f"Insufficient unexpired stock for {medicine.brand_name}: short by {remaining}.")
        return picks

    @classmethod
    def dispense(cls, *, patient, lines, user, prescription=None, admission=None):
        """lines: [{prescription_item?, medicine?, quantity}]"""
        if not lines:
            raise serializers.ValidationError({"lines": "Nothing to dispense."})
        with transaction.atomic():
            dispense = Dispense.objects.create(patient=patient, prescription=prescription, admission=admission, dispensed_by=user)
            total = Decimal("0")
            for line in lines:
                qty = int(line.get("quantity") or 0)
                if qty < 1:
                    raise serializers.ValidationError("Quantities must be at least 1.")
                rx_item = None
                if line.get("prescription_item"):
                    rx_item = PrescriptionItem.objects.select_for_update().select_related("medicine").get(pk=line["prescription_item"], prescription=prescription)
                    if rx_item.dispensed_quantity + qty > rx_item.quantity:
                        raise serializers.ValidationError(f"{rx_item.medicine.brand_name}: only {rx_item.quantity - rx_item.dispensed_quantity} left to dispense on this prescription.")
                    medicine = rx_item.medicine
                else:
                    medicine = Medicine.objects.get(pk=line.get("medicine"))
                    if medicine.requires_prescription:
                        raise serializers.ValidationError(f"{medicine.brand_name} requires a prescription.")
                for batch, take in cls._allocate(medicine, qty):
                    price = batch.mrp or medicine.unit_price
                    DispenseItem.objects.create(dispense=dispense, medicine=medicine, batch=batch, quantity=take, unit_price=price)
                    MedicineBatch.objects.filter(pk=batch.pk).update(quantity_available=F("quantity_available") - take)
                    total += price * take
                if rx_item:
                    rx_item.dispensed_quantity += qty
                    rx_item.save(update_fields=["dispensed_quantity", "updated_at"])
            dispense.total_amount = total
            dispense.save(update_fields=["total_amount", "updated_at"])
            if prescription:
                items = list(prescription.items.all())
                full = all(i.dispensed_quantity >= i.quantity for i in items)
                prescription.status = "dispensed" if full else "partially_dispensed"
                prescription.save(update_fields=["status", "updated_at"])
            from billing.services import BillingService
            BillingService.attach_dispense(dispense, user)
        return dispense

    @classmethod
    def return_item(cls, *, dispense_item, quantity, reason, restock, user):
        with transaction.atomic():
            item = DispenseItem.objects.select_for_update().select_related("dispense", "medicine", "batch").get(pk=dispense_item)
            if quantity < 1 or quantity > item.quantity - item.returned_quantity:
                raise serializers.ValidationError({"quantity": f"You can return at most {item.quantity - item.returned_quantity}."})
            item.returned_quantity += quantity
            item.save(update_fields=["returned_quantity", "updated_at"])
            if restock:
                MedicineBatch.objects.filter(pk=item.batch_id).update(quantity_available=F("quantity_available") + quantity)
            refund = item.unit_price * quantity
            ret = MedicineReturn.objects.create(dispense_item=item, quantity=quantity, reason=reason, restock=restock, refund_amount=refund, returned_by=user)
            from billing.services import BillingService
            BillingService.attach_return(ret, user)
        return ret

    @staticmethod
    def low_stock():
        rows = []
        today = timezone.localdate()
        for m in Medicine.objects.filter(is_active=True):
            qty = (m.batches.filter(expiry_date__gt=today).aggregate(s=Sum("quantity_available"))["s"] or 0)
            if qty <= m.reorder_level:
                rows.append({"id": m.pk, "medicine": str(m), "available": qty, "reorder_level": m.reorder_level})
        return sorted(rows, key=lambda r: r["available"])

    @staticmethod
    def expiring(days=60):
        from datetime import timedelta
        limit = timezone.localdate() + timedelta(days=days)
        qs = MedicineBatch.objects.filter(quantity_available__gt=0, expiry_date__lte=limit).select_related("medicine").order_by("expiry_date")
        return [{"id": b.pk, "medicine": str(b.medicine), "batch": b.batch_number, "expiry_date": b.expiry_date.isoformat(),
                 "quantity": b.quantity_available, "expired": b.expiry_date <= timezone.localdate()} for b in qs]
