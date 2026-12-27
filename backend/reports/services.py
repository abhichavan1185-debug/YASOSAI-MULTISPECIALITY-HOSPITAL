from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Avg, Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from accounts.roles import Role


def _dec(v):
    return str(v if v is not None else Decimal("0.00"))


class ReportService:
    """All report/analytics queries. Every figure is computed from live database rows."""

    @staticmethod
    def parse_range(params):
        today = timezone.localdate()
        try:
            end = date.fromisoformat(params.get("to", "")) if params.get("to") else today
            start = date.fromisoformat(params.get("from", "")) if params.get("from") else end - timedelta(days=29)
        except ValueError:
            raise ValueError("Dates must be YYYY-MM-DD.")
        if start > end:
            raise ValueError("'from' must not be after 'to'.")
        if (end - start).days > 731:
            raise ValueError("Range is limited to two years.")
        return start, end

    @staticmethod
    def daily(qs, field, agg=None):
        agg = agg or Count("id")
        return [{"date": r["d"].isoformat(), "value": float(r["v"] or 0)} for r in
                qs.annotate(d=TruncDate(field)).values("d").annotate(v=agg).order_by("d")]

    # ---------------- reports ----------------
    @classmethod
    def patients(cls, start, end):
        from patients.models import Patient
        qs = Patient.objects.filter(created_at__date__range=(start, end))
        return {"title": "Patient statistics",
                "summary": {"total_patients": Patient.objects.count(), "new_in_range": qs.count()},
                "breakdowns": {"gender": list(Patient.objects.values("gender").annotate(count=Count("id"))),
                               "blood_group": list(Patient.objects.values("blood_group").annotate(count=Count("id")))},
                "series": {"registrations": cls.daily(qs, "created_at")}}

    @classmethod
    def opd(cls, start, end):
        from opd.models import OPDVisit
        qs = OPDVisit.objects.filter(visit_date__range=(start, end)).exclude(status="cancelled")
        days = (end - start).days + 1
        return {"title": "OPD statistics",
                "summary": {"visits": qs.count(), "completed": qs.filter(status="completed").count(), "follow_ups": qs.filter(is_follow_up=True).count(),
                            "average_per_day": round(qs.count() / days, 1)},
                "breakdowns": {"department": list(qs.values(name=F("department__name")).annotate(count=Count("id")).order_by("-count"))},
                "series": {"visits": [{"date": r["visit_date"].isoformat(), "value": r["c"]} for r in qs.values("visit_date").annotate(c=Count("id")).order_by("visit_date")]}}

    @classmethod
    def ipd(cls, start, end):
        from admissions.models import Admission
        adm = Admission.objects.filter(admitted_at__date__range=(start, end))
        dis = Admission.objects.filter(discharged_at__date__range=(start, end))
        durations = [(a.discharged_at - a.admitted_at).total_seconds() / 86400 for a in dis.only("admitted_at", "discharged_at")]
        return {"title": "IPD statistics",
                "summary": {"admissions": adm.count(), "discharges": dis.count(), "currently_admitted": Admission.objects.exclude(status="discharged").count(),
                            "emergency_admissions": adm.filter(admission_type="emergency").count(),
                            "average_length_of_stay_days": round(sum(durations) / len(durations), 1) if durations else 0},
                "breakdowns": {"department": list(adm.values(name=F("department__name")).annotate(count=Count("id")).order_by("-count"))},
                "series": {"admissions": cls.daily(adm, "admitted_at"), "discharges": cls.daily(dis, "discharged_at")}}

    @classmethod
    def occupancy(cls, start=None, end=None):
        from wards.models import Bed, Ward
        total = Bed.objects.count()
        occ = Bed.objects.filter(status="occupied").count()
        wards = []
        for w in Ward.objects.filter(is_active=True):
            t = w.beds.count()
            o = w.beds.filter(status="occupied").count()
            wards.append({"ward": w.name, "type": w.ward_type, "total": t, "occupied": o, "available": w.beds.filter(status="available").count(),
                          "occupancy_percent": round(o * 100 / t, 1) if t else 0})
        return {"title": "Bed occupancy", "summary": {"total_beds": total, "occupied": occ, "occupancy_percent": round(occ * 100 / total, 1) if total else 0},
                "breakdowns": {"status": list(Bed.objects.values("status").annotate(count=Count("id"))), "wards": wards}}

    @classmethod
    def revenue(cls, start, end):
        from billing.models import Invoice, InvoiceItem, Payment
        inv = Invoice.objects.exclude(status="cancelled").filter(created_at__date__range=(start, end))
        pay = Payment.objects.filter(paid_at__date__range=(start, end))
        collected = (pay.filter(payment_type__in=["payment", "advance"]).exclude(method="advance_adjustment").aggregate(s=Sum("amount"))["s"] or 0)
        refunds = pay.filter(payment_type="refund").aggregate(s=Sum("amount"))["s"] or 0
        items = InvoiceItem.objects.filter(invoice__in=inv)
        return {"title": "Revenue",
                "summary": {"billed": _dec(inv.aggregate(s=Sum("total_amount"))["s"]), "collected": _dec(collected), "refunded": _dec(refunds),
                            "net_collected": _dec(collected - refunds), "invoices": inv.count()},
                "breakdowns": {"by_category": [{"category": r["category"], "amount": _dec(r["s"])} for r in items.values("category").annotate(s=Sum("amount")).order_by("-s")],
                               "by_method": [{"method": r["method"], "amount": _dec(r["s"])} for r in pay.filter(payment_type__in=["payment", "advance"]).exclude(method="advance_adjustment").values("method").annotate(s=Sum("amount"))]},
                "series": {"collections": cls.daily(pay.filter(payment_type__in=["payment", "advance"]).exclude(method="advance_adjustment"), "paid_at", Sum("amount"))}}

    @classmethod
    def outstanding(cls, start=None, end=None):
        from billing.models import Invoice
        qs = Invoice.objects.filter(balance_due__gt=0).exclude(status__in=["cancelled", "draft"]).select_related("patient")
        return {"title": "Outstanding payments", "summary": {"invoices": qs.count(), "total_outstanding": _dec(qs.aggregate(s=Sum("balance_due"))["s"])},
                "rows": [{"invoice": i.invoice_number, "patient": i.patient.full_name, "patient_id": i.patient.patient_id, "type": i.invoice_type,
                          "total": _dec(i.total_amount), "paid": _dec(i.amount_paid), "balance": _dec(i.balance_due), "date": i.created_at.date().isoformat()}
                         for i in qs.order_by("-balance_due")[:100]]}

    @classmethod
    def doctor_performance(cls, start, end):
        from doctors.models import Doctor
        rows = Doctor.objects.annotate(
            opd_total=Count("opd_visits", filter=Q(opd_visits__visit_date__range=(start, end)) & ~Q(opd_visits__status="cancelled"), distinct=True),
            opd_completed=Count("opd_visits", filter=Q(opd_visits__visit_date__range=(start, end), opd_visits__status="completed"), distinct=True),
            admissions_count=Count("admissions", filter=Q(admissions__admitted_at__date__range=(start, end)), distinct=True),
            surgeries_count=Count("surgeries_as_surgeon", filter=Q(surgeries_as_surgeon__scheduled_start__date__range=(start, end), surgeries_as_surgeon__status="completed"), distinct=True),
        ).select_related("user", "department")
        return {"title": "Doctor performance", "summary": {"doctors": rows.count()},
                "rows": [{"doctor": str(d), "department": d.department.name, "opd_visits": d.opd_total, "opd_completed": d.opd_completed,
                          "admissions": d.admissions_count, "surgeries_completed": d.surgeries_count} for d in rows.order_by("-opd_total")]}

    @classmethod
    def pharmacy(cls, start, end):
        from pharmacy.models import Dispense, DispenseItem
        from pharmacy.services import PharmacyService
        d = Dispense.objects.filter(created_at__date__range=(start, end))
        top = DispenseItem.objects.filter(dispense__in=d).values(name=F("medicine__brand_name")).annotate(qty=Sum("quantity")).order_by("-qty")[:10]
        return {"title": "Pharmacy", "summary": {"dispenses": d.count(), "sales_total": _dec(d.aggregate(s=Sum("total_amount"))["s"])},
                "breakdowns": {"top_medicines": list(top), "low_stock": PharmacyService.low_stock()[:20], "expiring": PharmacyService.expiring(60)[:20]},
                "series": {"sales": cls.daily(d, "created_at", Sum("total_amount"))}}

    @classmethod
    def laboratory(cls, start, end):
        from laboratory.models import LabOrder, LabOrderItem, LabResult
        o = LabOrder.objects.filter(created_at__date__range=(start, end))
        res = LabResult.objects.filter(order_item__order__in=o)
        return {"title": "Laboratory", "summary": {"orders": o.count(), "pending_reports": LabOrder.objects.exclude(status__in=["verified", "cancelled"]).count(),
                                                    "abnormal_results": res.exclude(flag__in=["normal", "n/a"]).count(), "critical_results": res.filter(flag="critical").count()},
                "breakdowns": {"by_status": list(o.values("status").annotate(count=Count("id"))),
                               "top_tests": list(LabOrderItem.objects.filter(order__in=o).values(name=F("test__name")).annotate(count=Count("id")).order_by("-count")[:10])},
                "series": {"orders": cls.daily(o, "created_at")}}

    @classmethod
    def inventory(cls, start=None, end=None):
        from inventory.models import InventoryItem
        from inventory.services import InventoryService
        value = InventoryItem.objects.filter(is_active=True).aggregate(v=Sum(F("quantity_on_hand") * F("unit_cost"), output_field=DecimalField()))["v"]
        alerts = InventoryService.alerts()
        return {"title": "Inventory", "summary": {"items": InventoryItem.objects.filter(is_active=True).count(), "stock_value": _dec(value),
                                                    "below_reorder": len(alerts["reorder"]), "expiring_or_expired": len(alerts["expiring"])},
                "breakdowns": alerts}

    @classmethod
    def departments(cls, start, end):
        from departments.models import Department
        rows = Department.objects.annotate(
            doctors_count=Count("doctors", distinct=True),
            opd=Count("opd_visits", filter=Q(opd_visits__visit_date__range=(start, end)) & ~Q(opd_visits__status="cancelled"), distinct=True),
            admissions_count=Count("admissions", filter=Q(admissions__admitted_at__date__range=(start, end)), distinct=True),
            appointments_count=Count("appointments", filter=Q(appointments__appointment_date__range=(start, end)), distinct=True))
        return {"title": "Department analytics", "summary": {"departments": rows.count()},
                "rows": [{"department": r.name, "doctors": r.doctors_count, "opd_visits": r.opd, "admissions": r.admissions_count, "appointments": r.appointments_count} for r in rows.order_by("-opd")]}


class DashboardService:
    """Role specific dashboard cards, all derived from live data."""

    @staticmethod
    def card(key, label, value, tone="neutral", link=None):
        return {"key": key, "label": label, "value": value, "tone": tone, "link": link}

    @classmethod
    def build(cls, user):
        method = getattr(cls, f"_{user.role}", cls._admin)
        if user.role in Role.ADMINS:
            method = cls._admin
        return {"role": user.role, "cards": method(user), "generated_at": timezone.now().isoformat()}

    @classmethod
    def _admin(cls, user):
        from admissions.models import Admission
        from appointments.models import Appointment
        from billing.models import Invoice, Payment
        from inventory.services import InventoryService
        from laboratory.models import LabOrder
        from opd.models import OPDVisit
        from patients.models import Patient
        from pharmacy.services import PharmacyService
        from wards.models import Bed
        today = timezone.localdate()
        collected = (Payment.objects.filter(paid_at__date=today, payment_type__in=["payment", "advance"]).exclude(method="advance_adjustment").aggregate(s=Sum("amount"))["s"] or 0)
        beds_total, beds_free = Bed.objects.count(), Bed.objects.filter(status="available").count()
        c = cls.card
        return [c("patients_today", "Patients registered today", Patient.objects.filter(created_at__date=today).count()),
                c("opd_today", "OPD visits today", OPDVisit.objects.filter(visit_date=today).exclude(status="cancelled").count()),
                c("appointments_today", "Appointments today", Appointment.objects.filter(appointment_date=today).exclude(status__in=["cancelled", "rescheduled"]).count()),
                c("admitted", "Currently admitted", Admission.objects.exclude(status="discharged").count()),
                c("beds", "Beds available", f"{beds_free} / {beds_total}"),
                c("revenue_today", "Collections today", _dec(collected)),
                c("outstanding", "Outstanding balance", _dec(Invoice.objects.exclude(status__in=["cancelled", "draft"]).aggregate(s=Sum("balance_due"))["s"]), "warning"),
                c("pending_lab", "Pending lab reports", LabOrder.objects.exclude(status__in=["verified", "cancelled"]).count(), "warning"),
                c("low_medicines", "Medicines low on stock", len(PharmacyService.low_stock()), "warning"),
                c("inventory_alerts", "Inventory reorder alerts", len(InventoryService.alerts()["reorder"]), "warning")]

    @classmethod
    def _doctor(cls, user):
        from admissions.models import Admission
        from appointments.models import Appointment
        from laboratory.models import LabOrder
        from opd.models import OPDVisit
        doc = getattr(user, "doctor_profile", None)
        today = timezone.localdate()
        c = cls.card
        if doc is None:
            return [c("note", "No doctor profile is linked to this login", "—", "warning")]
        return [c("appointments", "My appointments today", Appointment.objects.filter(doctor=doc, appointment_date=today).exclude(status__in=["cancelled", "rescheduled"]).count()),
                c("waiting", "Patients waiting", OPDVisit.objects.filter(doctor=doc, visit_date=today, status="waiting").count(), "warning"),
                c("in_consult", "In consultation", OPDVisit.objects.filter(doctor=doc, visit_date=today, status="in_consultation").count()),
                c("completed", "Completed today", OPDVisit.objects.filter(doctor=doc, visit_date=today, status="completed").count()),
                c("my_admitted", "My admitted patients", Admission.objects.filter(attending_doctor=doc).exclude(status="discharged").count()),
                c("lab_ready", "My lab reports awaiting review", LabOrder.objects.filter(doctor=doc, status="verified", created_at__date__gte=today - timedelta(days=7)).count())]

    @classmethod
    def _nurse(cls, user):
        from admissions.models import Admission
        from nursing.models import MedicationAdministration, NursingAssignment
        from wards.models import Bed
        now = timezone.now()
        c = cls.card
        return [c("admitted", "Admitted patients", Admission.objects.exclude(status="discharged").count()),
                c("assigned", "My assigned patients", NursingAssignment.objects.filter(nurse=user, end_date__isnull=True).count()),
                c("meds_due", "Medications due (next 4h)", MedicationAdministration.objects.filter(status="scheduled", scheduled_at__range=(now, now + timedelta(hours=4))).count(), "warning"),
                c("meds_overdue", "Medications overdue", MedicationAdministration.objects.filter(status="scheduled", scheduled_at__lt=now).count(), "danger"),
                c("beds_cleaning", "Beds awaiting cleaning", Bed.objects.filter(status="cleaning").count()),
                c("beds_free", "Beds available", Bed.objects.filter(status="available").count())]

    @classmethod
    def _receptionist(cls, user):
        from appointments.models import Appointment
        from emergency.models import EmergencyCase
        from opd.models import OPDVisit
        from patients.models import Patient
        from wards.models import Bed
        today = timezone.localdate()
        c = cls.card
        return [c("registered", "Patients registered today", Patient.objects.filter(created_at__date=today).count()),
                c("appointments", "Appointments today", Appointment.objects.filter(appointment_date=today).exclude(status__in=["cancelled", "rescheduled"]).count()),
                c("to_check_in", "Awaiting check-in", Appointment.objects.filter(appointment_date=today, status__in=["scheduled", "confirmed"]).count(), "warning"),
                c("opd_waiting", "OPD waiting", OPDVisit.objects.filter(visit_date=today, status="waiting").count()),
                c("er_waiting", "Emergency waiting", EmergencyCase.objects.filter(status__in=["waiting", "triaged"]).count(), "danger"),
                c("beds_free", "Beds available", Bed.objects.filter(status="available").count())]

    @classmethod
    def _pharmacist(cls, user):
        from pharmacy.models import Dispense, Prescription
        from pharmacy.services import PharmacyService
        today = timezone.localdate()
        c = cls.card
        return [c("pending_rx", "Prescriptions to dispense", Prescription.objects.filter(status__in=["issued", "partially_dispensed"]).count(), "warning"),
                c("dispensed_today", "Dispenses today", Dispense.objects.filter(created_at__date=today).count()),
                c("sales_today", "Pharmacy sales today", _dec(Dispense.objects.filter(created_at__date=today).aggregate(s=Sum("total_amount"))["s"])),
                c("low_stock", "Low-stock medicines", len(PharmacyService.low_stock()), "warning"),
                c("expiring", "Batches expiring ≤ 60 days", len(PharmacyService.expiring(60)), "danger")]

    @classmethod
    def _lab_technician(cls, user):
        from laboratory.models import LabOrder, LabResult
        today = timezone.localdate()
        c = cls.card
        return [c("requested", "Awaiting sample collection", LabOrder.objects.filter(status="requested").count(), "warning"),
                c("in_progress", "In progress", LabOrder.objects.filter(status__in=["sample_collected", "in_progress"]).count()),
                c("to_verify", "Awaiting verification", LabOrder.objects.filter(status="resulted").count(), "warning"),
                c("verified_today", "Verified today", LabOrder.objects.filter(status="verified", updated_at__date=today).count()),
                c("critical", "Critical results today", LabResult.objects.filter(flag="critical", created_at__date=today).count(), "danger"),
                c("stat", "STAT orders open", LabOrder.objects.filter(priority="stat").exclude(status__in=["verified", "cancelled"]).count(), "danger")]

    @classmethod
    def _billing_executive(cls, user):
        from billing.models import Invoice, Payment
        today = timezone.localdate()
        collected = (Payment.objects.filter(paid_at__date=today, payment_type__in=["payment", "advance"]).exclude(method="advance_adjustment").aggregate(s=Sum("amount"))["s"] or 0)
        c = cls.card
        return [c("collected", "Collected today", _dec(collected)),
                c("invoices_today", "Invoices today", Invoice.objects.filter(created_at__date=today).exclude(status="cancelled").count()),
                c("draft", "Draft invoices", Invoice.objects.filter(status="draft").count(), "warning"),
                c("partial", "Partially paid", Invoice.objects.filter(status="partially_paid").count(), "warning"),
                c("outstanding", "Total outstanding", _dec(Invoice.objects.exclude(status__in=["cancelled", "draft"]).aggregate(s=Sum("balance_due"))["s"]), "danger")]

    _accountant = _billing_executive

    @classmethod
    def _inventory_manager(cls, user):
        from inventory.models import PurchaseOrder
        from inventory.services import InventoryService
        a = InventoryService.alerts()
        c = cls.card
        return [c("reorder", "Items to reorder", len(a["reorder"]), "warning"), c("expiring", "Expiring / expired items", len(a["expiring"]), "danger"),
                c("open_po", "Open purchase orders", PurchaseOrder.objects.filter(status__in=["ordered", "partially_received"]).count()),
                c("draft_po", "Draft purchase orders", PurchaseOrder.objects.filter(status="draft").count())]

    @classmethod
    def _hr_manager(cls, user):
        from staff.models import Attendance, EmployeeProfile, LeaveRequest
        today = timezone.localdate()
        c = cls.card
        return [c("employees", "Active employees", EmployeeProfile.objects.filter(is_active=True).count()),
                c("present", "Present today", Attendance.objects.filter(date=today, status="present").count()),
                c("absent", "Absent today", Attendance.objects.filter(date=today, status="absent").count(), "warning"),
                c("leave_pending", "Leave requests pending", LeaveRequest.objects.filter(status="pending").count(), "warning")]

    @classmethod
    def _patient(cls, user):
        from appointments.models import Appointment
        from billing.models import Invoice
        from pharmacy.models import Prescription
        p = getattr(user, "patient_profile", None)
        c = cls.card
        if p is None:
            return [c("note", "No patient record is linked to this login", "—", "warning")]
        return [c("upcoming", "Upcoming appointments", Appointment.objects.filter(patient=p, appointment_date__gte=timezone.localdate()).exclude(status__in=["cancelled", "rescheduled", "completed"]).count()),
                c("rx", "Active prescriptions", Prescription.objects.filter(patient=p, status__in=["issued", "partially_dispensed"]).count()),
                c("unpaid", "Unpaid balance", _dec(Invoice.objects.filter(patient=p).exclude(status__in=["cancelled", "draft"]).aggregate(s=Sum("balance_due"))["s"]), "warning")]

    @classmethod
    def trend(cls, days=7):
        """Seven day OPD & collections trend for admin dashboards."""
        from billing.models import Payment
        from opd.models import OPDVisit
        end = timezone.localdate()
        start = end - timedelta(days=days - 1)
        visits = {r["visit_date"]: r["c"] for r in OPDVisit.objects.filter(visit_date__range=(start, end)).exclude(status="cancelled").values("visit_date").annotate(c=Count("id"))}
        coll = {r["d"]: r["s"] for r in Payment.objects.filter(paid_at__date__range=(start, end), payment_type__in=["payment", "advance"]).exclude(method="advance_adjustment").annotate(d=TruncDate("paid_at")).values("d").annotate(s=Sum("amount"))}
        return [{"date": (start + timedelta(days=i)).isoformat(), "opd_visits": visits.get(start + timedelta(days=i), 0),
                 "collections": float(coll.get(start + timedelta(days=i), 0) or 0)} for i in range(days)]
