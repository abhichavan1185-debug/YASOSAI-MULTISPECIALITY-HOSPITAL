from decimal import Decimal
from datetime import timedelta

from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q, Sum
from django.http import Http404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from admissions.models import Admission, BedHistory
from billing.models import Invoice
from core.audit import AuditService
from core.permissions import RoleAccessPermission
from core.views import ModelCollectionAPIView, ModelDetailAPIView
from discharge.models import DischargeRequest

from . import models
from .serializers import BedMaintenanceLogSerializer, BedSerializer, WardSerializer
from .services import BedOperationsService, WardSetupService


class WardCollectionAPIView(ModelCollectionAPIView):
    model = models.Ward
    serializer_class = WardSerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS
    delete_roles = Role.ADMINS


class WardDetailAPIView(ModelDetailAPIView):
    model = models.Ward
    serializer_class = WardSerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS
    delete_roles = Role.ADMINS


class BedCollectionAPIView(ModelCollectionAPIView):
    model = models.Bed
    serializer_class = BedSerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS + (Role.NURSE,)
    delete_roles = Role.ADMINS


class BedDetailAPIView(ModelDetailAPIView):
    model = models.Bed
    serializer_class = BedSerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS + (Role.NURSE,)
    delete_roles = Role.ADMINS


class BedMaintenanceLogCollectionAPIView(ModelCollectionAPIView):
    model = models.BedMaintenanceLog
    serializer_class = BedMaintenanceLogSerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS + (Role.NURSE,)
    delete_roles = Role.ADMINS


class BedMaintenanceLogDetailAPIView(ModelDetailAPIView):
    model = models.BedMaintenanceLog
    serializer_class = BedMaintenanceLogSerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS + (Role.NURSE,)
    delete_roles = Role.ADMINS


class BedActionBase(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.NURSE,)

    def get_bed(self, pk):
        try:
            return models.Bed.objects.select_related("ward").get(pk=pk)
        except models.Bed.DoesNotExist:
            raise Http404


class BedCompleteCleaningAPIView(BedActionBase):
    write_roles = Role.ADMINS + (Role.NURSE, Role.RECEPTIONIST)

    def post(self, request, pk):
        self.get_bed(pk)
        bed = BedOperationsService.complete_cleaning(pk, request.user, request.data.get("notes", ""))
        AuditService.log(request, "bed_cleaning_completed", "Bed", bed.pk)
        return Response(BedSerializer(bed, context={"request": request}).data)


class BedMarkMaintenanceAPIView(BedActionBase):
    write_roles = Role.ADMINS + (Role.NURSE,)

    def post(self, request, pk):
        self.get_bed(pk)
        exp_raw = request.data.get("expected_completion")
        exp_dt = parse_datetime(exp_raw) if exp_raw else None
        if exp_raw and exp_dt is None:
            raise serializers.ValidationError({"expected_completion": "Invalid ISO datetime."})
        bed, log = BedOperationsService.mark_maintenance(pk, request.data.get("reason", ""), request.user, expected_completion=exp_dt)
        AuditService.log(request, "bed_maintenance_started", "Bed", bed.pk, detail={"log_id": log.pk})
        return Response({"bed": BedSerializer(bed, context={"request": request}).data, "maintenance_log": BedMaintenanceLogSerializer(log, context={"request": request}).data})


class BedCompleteMaintenanceAPIView(BedActionBase):
    write_roles = Role.ADMINS + (Role.NURSE,)

    def post(self, request, pk):
        self.get_bed(pk)
        bed = BedOperationsService.complete_maintenance(pk, request.data.get("resolution_notes", ""), request.user)
        AuditService.log(request, "bed_maintenance_completed", "Bed", bed.pk)
        return Response(BedSerializer(bed, context={"request": request}).data)


class BedReserveAPIView(BedActionBase):
    write_roles = Role.ADMINS + (Role.NURSE, Role.RECEPTIONIST, Role.DOCTOR)

    def post(self, request, pk):
        self.get_bed(pk)
        bed = BedOperationsService.reserve(pk, request.data.get("notes", ""))
        AuditService.log(request, "bed_reserved", "Bed", bed.pk)
        return Response(BedSerializer(bed, context={"request": request}).data)


class BedReleaseReservationAPIView(BedActionBase):
    write_roles = Role.ADMINS + (Role.NURSE, Role.RECEPTIONIST, Role.DOCTOR)

    def post(self, request, pk):
        self.get_bed(pk)
        bed = BedOperationsService.release_reservation(pk)
        AuditService.log(request, "bed_reservation_released", "Bed", bed.pk)
        return Response(BedSerializer(bed, context={"request": request}).data)


class BedReleaseStaleAPIView(BedActionBase):
    write_roles = Role.ADMINS + (Role.NURSE, Role.RECEPTIONIST)

    def post(self, request, pk):
        self.get_bed(pk)
        bed = BedOperationsService.release_stale(pk, request.data.get("target_status", "cleaning"))
        AuditService.log(request, "bed_stale_released", "Bed", bed.pk)
        return Response(BedSerializer(bed, context={"request": request}).data)


class Setup60BedsAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS

    def post(self, request):
        res = WardSetupService.ensure_60_beds()
        AuditService.log(request, "wards_setup_60_beds", "Ward", "all", detail={"created_beds": res["created_beds"]})
        return Response(res)


def _build_bed_board_data(user):
    today = timezone.localdate()
    occupied = {
        a.bed_id: a
        for a in Admission.objects.exclude(status="discharged")
        .exclude(bed=None)
        .select_related("patient", "attending_doctor__user", "department")
    }
    adm_ids = [a.pk for a in occupied.values()]
    discharge_by_adm = {
        dr.admission_id: dr
        for dr in DischargeRequest.objects.filter(admission_id__in=adm_ids)
    }
    outstanding_by_adm = {
        row["admission_id"]: (row["s"] or Decimal("0.00"))
        for row in Invoice.objects.filter(admission_id__in=adm_ids)
        .exclude(status="cancelled")
        .values("admission_id")
        .annotate(s=Sum("balance_due"))
    }
    open_maint = {
        m.bed_id: m
        for m in models.BedMaintenanceLog.objects.filter(status="open").select_related("reported_by")
    }

    wards = []
    totals = {"total": 0, "operational": 0, "available": 0, "occupied": 0, "reserved": 0, "cleaning": 0, "maintenance": 0}
    for ward in models.Ward.objects.filter(is_active=True).select_related("in_charge", "department").prefetch_related("beds"):
        beds = []
        counts = {"available": 0, "occupied": 0, "reserved": 0, "cleaning": 0, "maintenance": 0}
        for bed in ward.beds.filter(is_active=True):
            adm = occupied.get(bed.pk)
            maint = open_maint.get(bed.pk)
            dr = discharge_by_adm.get(adm.pk) if adm else None
            counts[bed.status] = counts.get(bed.status, 0) + 1
            totals[bed.status] = totals.get(bed.status, 0) + 1
            totals["total"] += 1
            if bed.status != "maintenance":
                totals["operational"] += 1

            beds.append({
                "id": bed.pk,
                "ward_id": ward.pk,
                "ward_name": ward.name,
                "bed_number": bed.bed_number,
                "bed_type": bed.bed_type,
                "status": bed.status,
                "daily_charge": str(bed.daily_charge),
                "nursing_charge_per_day": str(bed.nursing_charge_per_day),
                "notes": bed.notes,
                "maintenance": (
                    {
                        "id": maint.pk,
                        "reason": maint.reason,
                        "started_at": maint.started_at,
                        "expected_completion": maint.expected_completion,
                        "reported_by": maint.reported_by.get_full_name() or maint.reported_by.username if maint.reported_by else None,
                    }
                    if maint
                    else None
                ),
                "admission": (
                    {
                        "id": adm.pk,
                        "admission_no": adm.admission_no,
                        "status": adm.status,
                        "patient_pk": adm.patient_id,
                        "patient": adm.patient.full_name,
                        "patient_id": adm.patient.patient_id,
                        "doctor": str(adm.attending_doctor),
                        "department": adm.department.name,
                        "admitted_at": adm.admitted_at,
                        "expected_discharge_date": adm.expected_discharge_date,
                        "discharge_request_id": dr.pk if dr else None,
                        "discharge_status": dr.status if dr else None,
                        "outstanding_balance": str(outstanding_by_adm.get(adm.pk, Decimal("0.00"))),
                    }
                    if adm and user.role != Role.PATIENT
                    else None
                ),
            })

        operational_ward = len(beds) - counts.get("maintenance", 0)
        occ_pct = round((counts.get("occupied", 0) / operational_ward) * 100, 1) if operational_ward > 0 else 0.0
        wards.append({
            "id": ward.pk,
            "code": ward.code,
            "name": ward.name,
            "ward_type": ward.ward_type,
            "floor": ward.floor,
            "in_charge": (ward.in_charge.get_full_name() or ward.in_charge.username) if ward.in_charge else None,
            "department": ward.department.name if ward.department else None,
            "total": len(beds),
            "operational": operational_ward,
            "occupancy_percent": occ_pct,
            "counts": counts,
            "beds": beds,
        })

    overall_occ = round((totals["occupied"] / totals["operational"]) * 100, 1) if totals["operational"] > 0 else 0.0
    summary = {
        **totals,
        "occupancy_percent": overall_occ,
        "occupancy_formula": "Occupied beds / Operational beds (excludes Under Maintenance & inactive beds)",
        "active_admissions": Admission.objects.exclude(status="discharged").count(),
        "today_admissions": Admission.objects.filter(admitted_at__date=today).count(),
        "today_discharges": Admission.objects.filter(discharged_at__date=today).count(),
    }
    return summary, wards


class WardOverviewAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    read_roles = Role.STAFF

    def get(self, request):
        summary, wards = _build_bed_board_data(request.user)
        return Response({"summary": summary, "wards": wards})


class WardReportsAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    read_roles = Role.STAFF

    def get(self, request):
        today = timezone.localdate()
        from_str = request.query_params.get("from") or (today - timedelta(days=29)).isoformat()
        to_str = request.query_params.get("to") or today.isoformat()
        try:
            start = timezone.datetime.fromisoformat(from_str).date()
            end = timezone.datetime.fromisoformat(to_str).date()
        except ValueError:
            raise serializers.ValidationError({"detail": "Invalid date format. Use YYYY-MM-DD."})

        summary, wards = _build_bed_board_data(request.user)
        admissions_in_range = Admission.objects.filter(admitted_at__date__gte=start, admitted_at__date__lte=end)
        discharges_in_range = Admission.objects.filter(status="discharged", discharged_at__date__gte=start, discharged_at__date__lte=end)

        los_agg = discharges_in_range.annotate(
            los=ExpressionWrapper(F("discharged_at") - F("admitted_at"), output_field=DurationField())
        ).aggregate(avg_los=Avg("los"))
        avg_los_days = round(los_agg["avg_los"].total_seconds() / 86400, 2) if los_agg["avg_los"] else 0.0

        ward_rows = []
        for w in wards:
            alloc_count = BedHistory.objects.filter(
                bed__ward_id=w["id"], assigned_at__date__gte=start, assigned_at__date__lte=end
            ).count()
            maint_count = models.BedMaintenanceLog.objects.filter(
                bed__ward_id=w["id"], started_at__date__gte=start, started_at__date__lte=end
            ).count()
            ward_rows.append({
                "ward_id": w["id"],
                "code": w["code"],
                "name": w["name"],
                "ward_type": w["ward_type"],
                "floor": w["floor"],
                "total_beds": w["total"],
                "operational_beds": w["operational"],
                "available": w["counts"].get("available", 0),
                "occupied": w["counts"].get("occupied", 0),
                "reserved": w["counts"].get("reserved", 0),
                "cleaning": w["counts"].get("cleaning", 0),
                "maintenance": w["counts"].get("maintenance", 0),
                "occupancy_percent": w["occupancy_percent"],
                "allocations_in_period": alloc_count,
                "maintenance_events": maint_count,
            })

        maintenance_rows = [
            {
                "id": m.pk,
                "bed_number": m.bed.bed_number,
                "ward": m.bed.ward.name,
                "reason": m.reason,
                "status": m.status,
                "reported_by": (m.reported_by.get_full_name() or m.reported_by.username) if m.reported_by else "—",
                "started_at": m.started_at,
                "completed_at": m.completed_at,
                "resolution_notes": m.resolution_notes,
            }
            for m in models.BedMaintenanceLog.objects.select_related("bed__ward", "reported_by").filter(
                Q(started_at__date__gte=start, started_at__date__lte=end) | Q(status="open")
            )[:100]
        ]

        return Response({
            "range": {"from": start.isoformat(), "to": end.isoformat()},
            "summary": {
                **summary,
                "period_admissions": admissions_in_range.count(),
                "period_discharges": discharges_in_range.count(),
                "avg_length_of_stay_days": avg_los_days,
                "open_maintenance_tickets": models.BedMaintenanceLog.objects.filter(status="open").count(),
            },
            "ward_breakdown": ward_rows,
            "maintenance_logs": maintenance_rows,
        })
