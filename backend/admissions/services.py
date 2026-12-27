from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from wards.models import Bed

from .models import Admission, BedHistory


class AdmissionService:
    @staticmethod
    def validate(attrs, instance=None):
        if instance is not None and "bed" in attrs and attrs["bed"] != instance.bed:
            raise serializers.ValidationError({"bed": "Use the transfer workflow to change a patient's bed."})
        if instance is None and attrs.get("bed") is not None and attrs["bed"].status != "available":
            raise serializers.ValidationError({"bed": "This bed is not available."})
        if instance is None and attrs.get("status", "admitted") != "admitted":
            raise serializers.ValidationError({"status": "A new admission must start as 'admitted'."})

    @staticmethod
    def _occupy(admission, bed, user, reason):
        bed.status = "occupied"
        bed.save(update_fields=["status", "updated_at"])
        BedHistory.objects.create(admission=admission, bed=bed, reason=reason, assigned_by=user, assigned_at=timezone.now())

    @classmethod
    def admit(cls, serializer, user):
        bed = serializer.validated_data.get("bed")
        with transaction.atomic():
            if bed is not None:
                bed = Bed.objects.select_for_update().get(pk=bed.pk)
                if bed.status not in ("available", "reserved"):
                    raise serializers.ValidationError({"bed": "This bed is no longer available."})
            admission = serializer.save(admitted_by=user)
            if bed is not None:
                cls._occupy(admission, bed, user, "Initial bed assignment")
        return admission

    @classmethod
    def create_admission(cls, user, bed=None, **fields):
        """Programmatic admission (used by emergency conversion)."""
        with transaction.atomic():
            if bed is not None:
                bed = Bed.objects.select_for_update().get(pk=bed.pk)
                if bed.status not in ("available", "reserved"):
                    raise serializers.ValidationError({"bed": "This bed is no longer available."})
            admission = Admission.objects.create(bed=bed, admitted_by=user, **fields)
            if bed is not None:
                cls._occupy(admission, bed, user, "Initial bed assignment")
        return admission

    @classmethod
    def transfer(cls, admission, new_bed, reason, user):
        if admission.status == "discharged":
            raise serializers.ValidationError("A discharged admission cannot be transferred.")
        with transaction.atomic():
            ids = sorted({new_bed.pk} | ({admission.bed_id} if admission.bed_id else set()))
            locked = {b.pk: b for b in Bed.objects.select_for_update().filter(pk__in=ids).order_by("pk")}
            target = locked[new_bed.pk]
            if admission.bed_id == target.pk:
                raise serializers.ValidationError({"bed": "Patient is already in this bed."})
            if target.status not in ("available", "reserved"):
                raise serializers.ValidationError({"bed": "Target bed is not available."})
            if admission.bed_id:
                old = locked[admission.bed_id]
                old.status = "cleaning"
                old.save(update_fields=["status", "updated_at"])
                BedHistory.objects.filter(admission=admission, released_at__isnull=True).update(released_at=timezone.now())
            admission.bed = target
            admission.save(update_fields=["bed", "updated_at"])
            cls._occupy(admission, target, user, reason or "Bed transfer")
        return admission

    @staticmethod
    def release_bed(admission):
        """Frees the patient's bed on discharge (bed goes to cleaning)."""
        if admission.bed_id:
            bed = Bed.objects.select_for_update().get(pk=admission.bed_id)
            bed.status = "cleaning"
            bed.save(update_fields=["status", "updated_at"])
        BedHistory.objects.filter(admission=admission, released_at__isnull=True).update(released_at=timezone.now())
