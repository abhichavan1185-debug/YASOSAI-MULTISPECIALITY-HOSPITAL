from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from admissions.models import Admission

from .models import Bed, BedMaintenanceLog, Ward

INITIAL_60_BED_WARDS = [
    {
        "code": "GEN",
        "name": "General Ward",
        "ward_type": "general",
        "bed_type": "general",
        "floor": "1",
        "target_beds": 20,
        "daily_charge": Decimal("1500.00"),
        "nursing_charge_per_day": Decimal("300.00"),
        "description": "Multi-bed general inpatient ward for medical and post-operative recovery.",
    },
    {
        "code": "SEMI",
        "name": "Semi-Private Ward",
        "ward_type": "semi_private",
        "bed_type": "semi_private",
        "floor": "1",
        "target_beds": 15,
        "daily_charge": Decimal("2500.00"),
        "nursing_charge_per_day": Decimal("400.00"),
        "description": "Twin-sharing semi-private inpatient accommodation.",
    },
    {
        "code": "PVT",
        "name": "Private Ward",
        "ward_type": "private",
        "bed_type": "private",
        "floor": "2",
        "target_beds": 10,
        "daily_charge": Decimal("4000.00"),
        "nursing_charge_per_day": Decimal("500.00"),
        "description": "Single-occupancy private patient rooms with attendant seating.",
    },
    {
        "code": "ICU",
        "name": "ICU",
        "ward_type": "icu",
        "bed_type": "icu",
        "floor": "2",
        "target_beds": 10,
        "daily_charge": Decimal("9000.00"),
        "nursing_charge_per_day": Decimal("1500.00"),
        "description": "Intensive Care Unit equipped for continuous critical monitoring.",
    },
    {
        "code": "EMER",
        "name": "Emergency Ward",
        "ward_type": "emergency",
        "bed_type": "emergency",
        "floor": "Ground",
        "target_beds": 5,
        "daily_charge": Decimal("3000.00"),
        "nursing_charge_per_day": Decimal("600.00"),
        "description": "Emergency observation and acute stabilization bays.",
    },
]


class WardSetupService:
    """Idempotently configures the initial 5-ward, 60-bed hospital layout."""

    @classmethod
    @transaction.atomic
    def ensure_60_beds(cls):
        created_wards = 0
        created_beds = 0
        summary = []

        for cfg in INITIAL_60_BED_WARDS:
            ward, w_created = Ward.objects.get_or_create(
                code=cfg["code"],
                defaults={
                    "name": cfg["name"],
                    "ward_type": cfg["ward_type"],
                    "floor": cfg["floor"],
                    "description": cfg["description"],
                    "is_active": True,
                },
            )
            if w_created:
                created_wards += 1

            # Backfill bed_type on existing beds in standard wards if still default
            existing_beds = list(ward.beds.order_by("id"))
            existing_numbers = {b.bed_number for b in existing_beds}
            for b in existing_beds:
                if b.bed_type == "general" and cfg["bed_type"] != "general":
                    b.bed_type = cfg["bed_type"]
                    b.save(update_fields=["bed_type", "updated_at"])

            current_count = len(existing_beds)
            seq = 1
            while current_count < cfg["target_beds"]:
                bed_no = f"{cfg['code']}-{seq:02d}"
                seq += 1
                if bed_no in existing_numbers:
                    continue
                Bed.objects.create(
                    ward=ward,
                    bed_number=bed_no,
                    bed_type=cfg["bed_type"],
                    status="available",
                    daily_charge=cfg["daily_charge"],
                    nursing_charge_per_day=cfg["nursing_charge_per_day"],
                    is_active=True,
                )
                existing_numbers.add(bed_no)
                current_count += 1
                created_beds += 1

            summary.append({
                "code": ward.code,
                "name": ward.name,
                "ward_type": ward.ward_type,
                "target": cfg["target_beds"],
                "actual": ward.beds.count(),
            })

        return {
            "created_wards": created_wards,
            "created_beds": created_beds,
            "standard_beds_total": sum(row["actual"] for row in summary),
            "all_beds_total": Bed.objects.count(),
            "wards": summary,
        }


class BedOperationsService:
    """Atomic, audited state transitions for bed cleaning, maintenance, and reservation."""

    @staticmethod
    def _has_active_admission(bed):
        return Admission.objects.filter(bed=bed).exclude(status="discharged").exists()

    @classmethod
    @transaction.atomic
    def complete_cleaning(cls, bed_id, user, notes=""):
        bed = Bed.objects.select_for_update().get(pk=bed_id)
        if bed.status != "cleaning":
            raise serializers.ValidationError({"status": f"Bed {bed.bed_number} is '{bed.status}', not 'cleaning'."})
        if cls._has_active_admission(bed):
            raise serializers.ValidationError("Cannot mark bed available while an active admission is assigned.")
        bed.status = "available"
        if notes:
            bed.notes = notes[:255]
        bed.save(update_fields=["status", "notes", "updated_at"])
        return bed

    @classmethod
    @transaction.atomic
    def mark_maintenance(cls, bed_id, reason, user, expected_completion=None):
        bed = Bed.objects.select_for_update().get(pk=bed_id)
        reason_clean = (reason or "").strip()
        if not reason_clean:
            raise serializers.ValidationError({"reason": "A maintenance reason is required."})
        if bed.status in ("occupied", "reserved") or cls._has_active_admission(bed):
            raise serializers.ValidationError(
                {"status": "Cannot place an occupied or reserved bed under maintenance. Transfer or release the patient first."}
            )
        if bed.status == "maintenance":
            raise serializers.ValidationError({"status": "This bed is already under maintenance."})

        bed.status = "maintenance"
        bed.notes = f"Maintenance: {reason_clean}"[:255]
        bed.save(update_fields=["status", "notes", "updated_at"])
        log = BedMaintenanceLog.objects.create(
            bed=bed,
            reason=reason_clean[:255],
            status="open",
            reported_by=user,
            started_at=timezone.now(),
            expected_completion=expected_completion,
        )
        return bed, log

    @classmethod
    @transaction.atomic
    def complete_maintenance(cls, bed_id, resolution_notes, user):
        bed = Bed.objects.select_for_update().get(pk=bed_id)
        if bed.status != "maintenance":
            raise serializers.ValidationError({"status": f"Bed {bed.bed_number} is not under maintenance."})
        if cls._has_active_admission(bed):
            raise serializers.ValidationError("Cannot mark bed available while an active admission is assigned.")

        now = timezone.now()
        notes = (resolution_notes or "").strip()[:255]
        BedMaintenanceLog.objects.filter(bed=bed, status="open").update(
            status="completed",
            completed_at=now,
            completed_by=user,
            resolution_notes=notes or "Maintenance completed",
        )
        bed.status = "available"
        bed.notes = ""
        bed.save(update_fields=["status", "notes", "updated_at"])
        return bed

    @classmethod
    @transaction.atomic
    def reserve(cls, bed_id, notes=""):
        bed = Bed.objects.select_for_update().get(pk=bed_id)
        if bed.status != "available" or cls._has_active_admission(bed):
            raise serializers.ValidationError({"status": f"Only available beds can be reserved (current: {bed.status})."})
        bed.status = "reserved"
        if notes:
            bed.notes = f"Reserved: {notes}"[:255]
        bed.save(update_fields=["status", "notes", "updated_at"])
        return bed

    @classmethod
    @transaction.atomic
    def release_reservation(cls, bed_id):
        bed = Bed.objects.select_for_update().get(pk=bed_id)
        if bed.status != "reserved":
            raise serializers.ValidationError({"status": f"Bed {bed.bed_number} is not reserved."})
        if cls._has_active_admission(bed):
            raise serializers.ValidationError("Cannot release reservation while linked to an active admission.")
        bed.status = "available"
        bed.notes = ""
        bed.save(update_fields=["status", "notes", "updated_at"])
        return bed

    @classmethod
    @transaction.atomic
    def release_stale(cls, bed_id, target_status="cleaning"):
        """Releases an orphaned occupied bed when no active (non-discharged) admission remains."""
        if target_status not in ("cleaning", "available"):
            raise serializers.ValidationError({"status": "Target status must be 'cleaning' or 'available'."})
        bed = Bed.objects.select_for_update().get(pk=bed_id)
        if bed.status != "occupied":
            raise serializers.ValidationError({"status": f"Bed {bed.bed_number} is '{bed.status}', not 'occupied'."})
        if cls._has_active_admission(bed):
            raise serializers.ValidationError({"status": "Bed still has an active admission. Complete discharge or transfer first."})
        bed.status = target_status
        bed.notes = ""
        bed.save(update_fields=["status", "notes", "updated_at"])
        return bed
