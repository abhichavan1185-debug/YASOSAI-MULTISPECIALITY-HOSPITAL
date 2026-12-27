from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from medical_records.services import MedicalRecordService
from notifications.services import NotificationService

from .models import LabOrder, LabOrderItem, LabResult, LabSample, LabTest, LabTestParameter


class LabService:
    @staticmethod
    def validate_result(attrs, instance=None):
        item = attrs.get("order_item") or (instance.order_item if instance else None)
        param = attrs.get("parameter") or (instance.parameter if instance else None)
        if item and param and param.test_id != item.test_id:
            raise serializers.ValidationError({"parameter": "Parameter does not belong to the ordered test."})
        if instance is not None and instance.verified_at:
            raise serializers.ValidationError("Verified results cannot be edited.")

    @staticmethod
    def place_order(*, patient, test_ids, user, doctor=None, opd_visit=None, admission=None, priority="routine", notes=""):
        tests = list(LabTest.objects.filter(pk__in=test_ids, is_active=True))
        if not tests or len(tests) != len(set(test_ids)):
            raise serializers.ValidationError({"tests": "Select at least one valid active test."})
        with transaction.atomic():
            order = LabOrder.objects.create(patient=patient, doctor=doctor, opd_visit=opd_visit, admission=admission,
                                            priority=priority, clinical_notes=notes, created_by=user)
            LabOrderItem.objects.bulk_create([LabOrderItem(order=order, test=t, price=t.price) for t in tests])
        return order

    @staticmethod
    def collect_sample(order, user, sample_type="", notes=""):
        if order.status not in ("requested", "sample_collected"):
            raise serializers.ValidationError("Samples can only be collected for requested orders.")
        with transaction.atomic():
            default_type = order.items.select_related("test").first().test.sample_type
            sample = LabSample.objects.create(order=order, sample_type=sample_type or default_type, collected_by=user, notes=notes)
            order.status = "sample_collected"
            order.save(update_fields=["status", "updated_at"])
        return sample

    @staticmethod
    def enter_results(order, rows, user):
        if order.status in ("verified", "cancelled", "requested"):
            raise serializers.ValidationError("Results can only be entered after sample collection and before verification.")
        items = {i.pk: i for i in order.items.select_related("test")}
        with transaction.atomic():
            for row in rows:
                item = items.get(row.get("order_item"))
                try:
                    param = LabTestParameter.objects.get(pk=row.get("parameter"))
                except (LabTestParameter.DoesNotExist, ValueError, TypeError):
                    raise serializers.ValidationError("Unknown test parameter.")
                if item is None or param.test_id != item.test_id:
                    raise serializers.ValidationError("Result row does not match this order.")
                value = str(row.get("value", "")).strip()
                if value == "":
                    raise serializers.ValidationError(f"Value required for {param.name}.")
                existing = LabResult.objects.filter(order_item=item, parameter=param).first()
                if existing and existing.verified_at:
                    raise serializers.ValidationError(f"{param.name} is already verified.")
                result = existing or LabResult(order_item=item, parameter=param)
                result.value, result.remarks, result.entered_by = value, row.get("remarks", ""), user
                result.save()
            expected = sum(i.test.parameters.count() for i in items.values())
            entered = LabResult.objects.filter(order_item__order=order).count()
            order.status = "resulted" if expected and entered >= expected else "in_progress"
            order.save(update_fields=["status", "updated_at"])
        return order

    @staticmethod
    def verify(order, user):
        if order.status != "resulted":
            raise serializers.ValidationError("Only fully resulted orders can be verified.")
        with transaction.atomic():
            results = LabResult.objects.filter(order_item__order=order)
            results.update(verified_by=user, verified_at=timezone.now())
            order.status = "verified"
            order.save(update_fields=["status", "updated_at"])
            abnormal = list(results.exclude(flag__in=["normal", "n/a"]).select_related("parameter"))
            summary = "; ".join(f"{r.parameter.name}: {r.value} {r.parameter.unit} ({r.flag})" for r in abnormal) or "All values within reference range."
            MedicalRecordService.log(order.patient, "laboratory", f"Lab report {order.order_number}", summary, order.doctor, "laboratory", order.pk, user)
            critical = [r for r in abnormal if r.flag == "critical"]
            if order.doctor and order.doctor.user:
                NotificationService.notify(
                    order.doctor.user, f"Lab report ready: {order.order_number}", summary,
                    "critical" if critical else "info", "laboratory", f"/laboratory/lab-orders/{order.pk}")
        return order
