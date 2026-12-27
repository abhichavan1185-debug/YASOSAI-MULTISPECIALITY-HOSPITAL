"""Extended read and controlled-write tools across all YASOSAI hospital modules."""
from datetime import date
from decimal import Decimal

from django.db.models import F, Q, Sum
from django.utils import timezone

from accounts.roles import Role

from .models import PendingAction


def _parse_date(args, key="date"):
    val = args.get(key)
    if not val:
        return timezone.localdate()
    try:
        return date.fromisoformat(str(val))
    except ValueError:
        raise ValueError(f"{key} must be YYYY-MM-DD")


def _resolve_patient(user, patient_id=None):
    """Resolves a Patient by patient_id or PK while enforcing patient-role isolation."""
    from patients.models import Patient

    if user.role == Role.PATIENT:
        p = getattr(user, "patient_profile", None)
        if not p:
            raise ValueError("Your user account is not linked to a patient record.")
        if patient_id and str(patient_id).upper() not in (p.patient_id.upper(), str(p.pk)):
            raise ValueError("Patients can only access their own records.")
        return p

    if not patient_id:
        raise ValueError("patient_id is required.")
    key = str(patient_id).strip()
    p = Patient.objects.filter(Q(patient_id__iexact=key) | (Q(pk=int(key)) if key.isdigit() else Q(pk=-1))).first()
    if not p:
        raise ValueError(f"No patient found for '{patient_id}'.")
    return p


class ExtendedToolHandlers:
    # ---- READ TOOLS ----
    @staticmethod
    def search_patients(user, args):
        from patients.models import Patient

        if user.role == Role.PATIENT:
            p = _resolve_patient(user)
            return {"count": 1, "patients": [{"id": p.pk, "patient_id": p.patient_id, "name": p.full_name, "phone": p.phone, "gender": p.gender, "age": p.age}]}

        q = (args.get("query") or "").strip()
        qs = Patient.objects.filter(is_active=True)
        if q:
            qs = qs.filter(Q(patient_id__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(phone__icontains=q))
        rows = [{"id": p.pk, "patient_id": p.patient_id, "name": p.full_name, "phone": p.phone, "gender": p.gender, "age": p.age, "blood_group": p.blood_group} for p in qs[:20]]
        return {"count": len(rows), "patients": rows}

    @staticmethod
    def list_doctors(user, args):
        from doctors.models import Doctor

        qs = Doctor.objects.select_related("user", "department").filter(is_available=True)
        q = (args.get("query") or args.get("department") or "").strip()
        if q:
            qs = qs.filter(Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) | Q(department__name__icontains=q) | Q(specialization__icontains=q))
        return {
            "count": qs.count(),
            "doctors": [
                {
                    "id": d.pk,
                    "name": str(d),
                    "department": d.department.name,
                    "specialization": d.specialization,
                    "consultation_fee": str(d.consultation_fee),
                    "experience_years": d.experience_years,
                }
                for d in qs[:25]
            ],
        }

    @staticmethod
    def opd_queue(user, args):
        from opd.models import OPDVisit

        day = _parse_date(args)
        qs = OPDVisit.objects.filter(visit_date=day).exclude(status="cancelled").select_related("patient", "doctor__user", "department")
        if user.role == Role.DOCTOR and hasattr(user, "doctor_profile"):
            qs = qs.filter(doctor=user.doctor_profile)
        elif args.get("doctor_id"):
            qs = qs.filter(doctor_id=args["doctor_id"])
        if args.get("status"):
            qs = qs.filter(status=args["status"])
        return {
            "date": day.isoformat(),
            "count": qs.count(),
            "visits": [
                {"id": v.pk, "token": v.token_number, "patient": v.patient.full_name, "patient_id": v.patient.patient_id, "doctor": str(v.doctor), "department": v.department.name, "status": v.status, "complaint": v.chief_complaint}
                for v in qs.order_by("doctor_id", "token_number")[:30]
            ],
        }

    @staticmethod
    def patient_appointments(user, args):
        from appointments.models import Appointment

        p = _resolve_patient(user, args.get("patient_id"))
        qs = Appointment.objects.filter(patient=p).select_related("doctor__user", "department").order_by("-appointment_date", "-start_time")
        return {
            "patient": p.full_name,
            "patient_id": p.patient_id,
            "appointments": [
                {"id": a.pk, "date": a.appointment_date.isoformat(), "time": a.start_time.strftime("%H:%M"), "doctor": str(a.doctor), "department": a.department.name, "status": a.status, "token": a.token_number}
                for a in qs[:20]
            ],
        }

    @staticmethod
    def admission_details(user, args):
        from admissions.models import Admission

        qs = Admission.objects.select_related("patient", "attending_doctor__user", "department", "bed__ward")
        if args.get("patient_id"):
            p = _resolve_patient(user, args["patient_id"])
            qs = qs.filter(patient=p)
        elif user.role == Role.PATIENT:
            qs = qs.filter(patient=_resolve_patient(user))
        if args.get("active_only", True):
            qs = qs.exclude(status="discharged")
        return {
            "count": qs.count(),
            "admissions": [
                {
                    "id": a.pk,
                    "admission_no": a.admission_no,
                    "patient": a.patient.full_name,
                    "patient_id": a.patient.patient_id,
                    "doctor": str(a.attending_doctor),
                    "ward": a.bed.ward.name if a.bed else None,
                    "bed": a.bed.bed_number if a.bed else None,
                    "status": a.status,
                    "admitted_at": a.admitted_at.isoformat(),
                    "provisional_diagnosis": a.provisional_diagnosis,
                }
                for a in qs[:20]
            ],
        }

    @staticmethod
    def discharge_status(user, args):
        from discharge.models import DischargeRequest

        qs = DischargeRequest.objects.select_related("admission__patient", "admission__attending_doctor__user")
        if args.get("patient_id"):
            p = _resolve_patient(user, args["patient_id"])
            qs = qs.filter(admission__patient=p)
        elif user.role == Role.PATIENT:
            qs = qs.filter(admission__patient=_resolve_patient(user))
        if args.get("status"):
            qs = qs.filter(status=args["status"])
        return {
            "count": qs.count(),
            "requests": [
                {
                    "id": r.pk,
                    "admission_no": r.admission.admission_no,
                    "patient": r.admission.patient.full_name,
                    "patient_id": r.admission.patient.patient_id,
                    "status": r.status,
                    "remarks": r.remarks,
                }
                for r in qs[:20]
            ],
        }

    @staticmethod
    def invoice_details(user, args):
        from billing.models import Invoice

        inv_key = str(args.get("invoice_number") or args.get("invoice_id") or "").strip()
        qs = Invoice.objects.select_related("patient", "department").prefetch_related("items", "payments")
        if user.role == Role.PATIENT:
            qs = qs.filter(patient=_resolve_patient(user))
        if inv_key:
            inv = qs.filter(Q(invoice_number__iexact=inv_key) | (Q(pk=int(inv_key)) if inv_key.isdigit() else Q(pk=-1))).first()
        elif args.get("patient_id"):
            p = _resolve_patient(user, args["patient_id"])
            inv = qs.filter(patient=p).order_by("-id").first()
        else:
            raise ValueError("Provide invoice_number, invoice_id, or patient_id.")
        if not inv:
            raise ValueError("Invoice not found.")
        return {
            "id": inv.pk,
            "invoice_number": inv.invoice_number,
            "patient": inv.patient.full_name,
            "patient_id": inv.patient.patient_id,
            "invoice_type": inv.get_invoice_type_display(),
            "status": inv.status,
            "invoice_date": inv.invoice_date.isoformat(),
            "subtotal": str(inv.subtotal),
            "discount": str(inv.discount_amount),
            "cgst": str(inv.total_cgst),
            "sgst": str(inv.total_sgst),
            "igst": str(inv.total_igst),
            "total_amount": str(inv.total_amount),
            "amount_paid": str(inv.amount_paid),
            "balance_due": str(inv.balance_due),
            "items": [{"description": i.description, "hsn_sac": i.hsn_sac, "qty": str(i.quantity), "unit_price": str(i.unit_price), "gst_rate": str(i.gst_rate), "amount": str(i.amount)} for i in inv.items.all()],
        }

    @staticmethod
    def pending_invoices(user, args):
        from billing.models import Invoice

        qs = Invoice.objects.filter(balance_due__gt=0).exclude(status__in=["cancelled", "refunded"]).select_related("patient")
        if user.role == Role.PATIENT:
            qs = qs.filter(patient=_resolve_patient(user))
        elif args.get("patient_id"):
            qs = qs.filter(patient=_resolve_patient(user, args["patient_id"]))
        total_due = qs.aggregate(t=Sum("balance_due"))["t"] or Decimal("0.00")
        return {
            "count": qs.count(),
            "total_balance_due": str(total_due),
            "invoices": [
                {"id": i.pk, "invoice_number": i.invoice_number, "patient": i.patient.full_name, "patient_id": i.patient.patient_id, "total_amount": str(i.total_amount), "balance_due": str(i.balance_due), "status": i.status}
                for i in qs.order_by("-id")[:20]
            ],
        }

    @staticmethod
    def explain_lab_report(user, args):
        from laboratory.models import LabOrder, LabResult

        qs = LabOrder.objects.select_related("patient", "doctor__user")
        if user.role == Role.PATIENT:
            qs = qs.filter(patient=_resolve_patient(user))
        elif args.get("patient_id"):
            qs = qs.filter(patient=_resolve_patient(user, args["patient_id"]))
        if args.get("order_number"):
            qs = qs.filter(order_number__iexact=args["order_number"])
        order = qs.order_by("-id").first()
        if not order:
            raise ValueError("No laboratory order found.")
        results = LabResult.objects.filter(order_item__order=order).select_related("parameter", "order_item__test")
        return {
            "order_number": order.order_number,
            "patient": order.patient.full_name,
            "patient_id": order.patient.patient_id,
            "status": order.status,
            "results": [
                {
                    "test": r.order_item.test.name,
                    "parameter": r.parameter.name,
                    "value": r.value,
                    "unit": r.parameter.unit,
                    "ref_low": str(r.parameter.ref_low) if r.parameter.ref_low is not None else None,
                    "ref_high": str(r.parameter.ref_high) if r.parameter.ref_high is not None else None,
                    "reference_text": r.parameter.reference_text,
                    "flag": r.flag,
                }
                for r in results
            ],
            "note": "Values and reference ranges are from the hospital laboratory record. Only a qualified clinician can provide a medical diagnosis.",
        }

    @staticmethod
    def radiology_reports(user, args):
        from radiology.models import RadiologyOrder

        qs = RadiologyOrder.objects.select_related("patient", "study", "report")
        if user.role == Role.PATIENT:
            qs = qs.filter(patient=_resolve_patient(user))
        elif args.get("patient_id"):
            qs = qs.filter(patient=_resolve_patient(user, args["patient_id"]))
        return {
            "count": qs.count(),
            "orders": [
                {
                    "order_number": o.order_number,
                    "patient": o.patient.full_name,
                    "study": o.study.name,
                    "modality": o.study.modality,
                    "status": o.status,
                    "findings": o.report.findings if hasattr(o, "report") else None,
                    "impression": o.report.impression if hasattr(o, "report") else None,
                }
                for o in qs.order_by("-id")[:15]
            ],
        }

    @staticmethod
    def search_medicines(user, args):
        from pharmacy.models import Medicine, MedicineBatch

        today = timezone.localdate()
        q = (args.get("query") or "").strip()
        qs = Medicine.objects.filter(is_active=True)
        if q:
            qs = qs.filter(Q(brand_name__icontains=q) | Q(generic_name__icontains=q) | Q(code__icontains=q))
        out = []
        for m in qs[:20]:
            avail = MedicineBatch.objects.filter(medicine=m, expiry_date__gte=today, quantity_available__gt=0).aggregate(t=Sum("quantity_available"))["t"] or 0
            out.append({"id": m.pk, "code": m.code, "brand_name": m.brand_name, "generic_name": m.generic_name, "form": m.form, "strength": m.strength, "unit_price": str(m.unit_price), "available_stock": avail, "reorder_level": m.reorder_level})
        return {"count": len(out), "medicines": out}

    @staticmethod
    def inventory_status(user, args):
        from inventory.models import InventoryItem

        qs = InventoryItem.objects.filter(is_active=True)
        q = (args.get("query") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(category__icontains=q))
        if args.get("low_stock_only"):
            qs = qs.filter(quantity_on_hand__lte=F("reorder_level"))
        return {
            "count": qs.count(),
            "items": [
                {"id": i.pk, "code": i.code, "name": i.name, "category": i.category, "quantity_on_hand": i.quantity_on_hand, "reorder_level": i.reorder_level, "unit": i.unit, "location": i.location}
                for i in qs[:25]
            ],
        }

    @staticmethod
    def nursing_tasks(user, args):
        from nursing.models import CarePlan, MedicationAdministration, NursingAssignment

        active_adm = {"admission__status__in": ["admitted", "icu", "observation"]}
        assignments = NursingAssignment.objects.filter(**active_adm).select_related("admission__patient", "nurse", "admission__bed")
        due_meds = MedicationAdministration.objects.filter(**active_adm, status="scheduled").select_related("admission__patient", "medicine")
        care_plans = CarePlan.objects.filter(**active_adm, status="active").select_related("admission__patient")
        return {
            "active_assignments": [{"patient": a.admission.patient.full_name, "bed": str(a.admission.bed or ""), "nurse": a.nurse.get_full_name() or a.nurse.username, "shift": a.shift} for a in assignments[:15]],
            "scheduled_medications": [{"patient": m.admission.patient.full_name, "medicine": str(m.medicine), "dose": m.dose, "scheduled_at": m.scheduled_at.isoformat()} for m in due_meds[:15]],
            "active_care_plans": care_plans.count(),
        }

    @staticmethod
    def emergency_cases(user, args):
        from emergency.models import EmergencyCase

        qs = EmergencyCase.objects.exclude(status="discharged").select_related("patient", "assigned_doctor__user", "bed").order_by("-arrived_at")
        return {
            "count": qs.count(),
            "cases": [
                {
                    "id": c.pk,
                    "case_number": c.case_number,
                    "patient": c.patient.full_name if c.patient else (c.unidentified_name or "Unidentified"),
                    "triage_level": c.triage_level,
                    "status": c.status,
                    "chief_complaint": c.chief_complaint,
                    "doctor": str(c.assigned_doctor) if c.assigned_doctor else None,
                }
                for c in qs[:20]
            ],
        }

    @staticmethod
    def ot_schedule(user, args):
        from operation_theatre.models import OTRoom, Surgery

        day = _parse_date(args)
        rooms = list(OTRoom.objects.values("id", "code", "name", "status"))
        surgeries = Surgery.objects.filter(scheduled_start__date=day).select_related("patient", "ot_room", "surgeon__user")
        return {
            "date": day.isoformat(),
            "rooms": rooms,
            "surgeries": [
                {"id": s.pk, "procedure": s.procedure_name, "patient": s.patient.full_name, "ot_room": s.ot_room.name, "surgeon": str(s.surgeon), "start": s.scheduled_start.isoformat(), "status": s.status, "priority": s.priority}
                for s in surgeries[:20]
            ],
        }

    @staticmethod
    def staff_directory(user, args):
        from departments.models import Department
        from staff.models import EmployeeProfile

        depts = list(Department.objects.filter(is_active=True).values("id", "code", "name", "location", "is_clinical"))
        qs = EmployeeProfile.objects.filter(is_active=True).select_related("user", "department")
        q = (args.get("query") or "").strip()
        if q:
            qs = qs.filter(Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) | Q(designation__icontains=q) | Q(department__name__icontains=q))
        return {
            "departments": depts,
            "staff_count": qs.count(),
            "staff": [{"code": e.employee_code, "name": e.user.get_full_name() or e.user.username, "designation": e.designation, "department": e.department.name if e.department else None} for e in qs[:25]],
        }

    @staticmethod
    def hospital_reports(user, args):
        from reports.services import ReportService

        today = timezone.localdate()
        start = _parse_date(args, "from") if args.get("from") else today
        end = _parse_date(args, "to") if args.get("to") else today
        return {
            "period": {"from": start.isoformat(), "to": end.isoformat()},
            "revenue": ReportService.revenue(start, end)["summary"],
            "occupancy": ReportService.occupancy()["summary"],
            "opd_by_department": ReportService.opd_by_department(start, end)[:10],
            "appointments_summary": ReportService.appointments_summary(start, end),
        }

    @staticmethod
    def software_workflow_help(user, args):
        topic = (args.get("topic") or "overview").lower()
        guides = {
            "discharge": "Discharge Workflow: 1) Doctor/Nurse initiates DischargeRequest on an active Admission -> 2) Doctor approves clinically + prepares DischargeSummary -> 3) Billing Executive clears billing (or forces clearance with reason) -> 4) Doctor/Nurse completes discharge (auto-frees bed and sets admission status='discharged') -> 5) Download Discharge Summary PDF.",
            "billing": "Billing Workflow (Indian GST): 1) Create Invoice (14 types: OPD, IPD, Discharge Final Bill, Pharmacy, Lab, etc.) -> 2) Add InvoiceItems with HSN/SAC codes (Clinical SAC 999312 = 0% exempt; Pharmacy HSN 3004 = 5-12% GST; Room rent >5000 = 5% GST). Intra-state splits CGST+SGST 50/50; inter-state uses IGST -> 3) Record Payments or apply Advance Deposit -> 4) Issue Credit Note if adjustment needed -> 5) Download Tax Invoice PDF.",
            "opd": "OPD & Appointment Workflow: 1) Book Appointment (auto-validates doctor schedule & leaves, assigns token) -> 2) Register OPD Visit -> 3) Record Vitals -> 4) Doctor Consultation & Prescribe / Order Lab/Radiology -> 5) Complete OPD Visit -> 6) Generate OPD Invoice.",
            "overview": "YASOSAI Hospital modules: Patients, Appointments, Doctors, OPD, Admissions & Wards (Bed Board), Nursing, Emergency, Operation Theatre, Laboratory, Radiology, Pharmacy, Inventory, Billing (GST + PDF), Discharge, Staff/HR, Reports, Notifications, and AI Assistant.",
        }
        for k, v in guides.items():
            if k in topic:
                return {"topic": k, "guide": v}
        return {"topic": "overview", "guide": guides["overview"], "available_topics": list(guides.keys())}

    # ---- CONTROLLED WRITE PROPOSAL TOOLS (Human-in-the-Loop PendingAction) ----
    @staticmethod
    def propose_register_patient(user, args, conversation=None):
        from patients.models import Patient

        first = str(args.get("first_name", "")).strip()
        last = str(args.get("last_name", "")).strip()
        phone = str(args.get("phone", "")).strip()
        gender = str(args.get("gender", "")).lower().strip()
        dob_str = str(args.get("date_of_birth", "")).strip()
        if not (first and phone and gender in ("male", "female", "other") and dob_str):
            raise ValueError("Required: first_name, phone, gender (male/female/other), date_of_birth (YYYY-MM-DD).")
        dob = date.fromisoformat(dob_str)
        dup = Patient.objects.filter(first_name__iexact=first, last_name__iexact=last, date_of_birth=dob, phone=phone).first()
        if dup:
            raise ValueError(f"Possible duplicate patient already exists: {dup.full_name} ({dup.patient_id}).")
        payload = {
            "first_name": first,
            "last_name": last,
            "date_of_birth": dob.isoformat(),
            "gender": gender,
            "phone": phone,
            "blood_group": args.get("blood_group", "unknown"),
            "city": args.get("city", ""),
            "address_line": args.get("address_line", ""),
        }
        summary = f"Register new patient {first} {last} ({gender}, DOB {dob}, Phone {phone})."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="register_patient", summary=summary, payload=payload)
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_cancel_appointment(user, args, conversation=None):
        from appointments.models import Appointment

        appt = Appointment.objects.filter(pk=args.get("appointment_id")).select_related("patient", "doctor").first()
        if not appt:
            raise ValueError("Appointment not found.")
        if user.role == Role.PATIENT and appt.patient.user_id != user.pk:
            raise ValueError("Patients can only cancel their own appointments.")
        reason = str(args.get("reason", "Cancelled via AI assistant"))[:255]
        summary = f"Cancel appointment #{appt.pk} for {appt.patient.full_name} with {appt.doctor} on {appt.appointment_date} at {appt.start_time:%H:%M}."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="cancel_appointment", summary=summary, payload={"appointment_id": appt.pk, "reason": reason})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_reschedule_appointment(user, args, conversation=None):
        from appointments.models import Appointment

        appt = Appointment.objects.filter(pk=args.get("appointment_id")).select_related("patient", "doctor").first()
        if not appt:
            raise ValueError("Appointment not found.")
        if user.role == Role.PATIENT and appt.patient.user_id != user.pk:
            raise ValueError("Patients can only reschedule their own appointments.")
        new_date = _parse_date(args, "date")
        start, end = str(args.get("start_time", ""))[:5], str(args.get("end_time", ""))[:5]
        if not (start and end):
            raise ValueError("start_time and end_time (HH:MM) are required.")
        summary = f"Reschedule appointment #{appt.pk} ({appt.patient.full_name}) to {new_date} {start}-{end}."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="reschedule_appointment", summary=summary, payload={"appointment_id": appt.pk, "date": new_date.isoformat(), "start_time": start + ":00", "end_time": end + ":00"})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_opd_registration(user, args, conversation=None):
        from doctors.models import Doctor

        p = _resolve_patient(user, args.get("patient_id"))
        doc = Doctor.objects.filter(pk=args.get("doctor_id")).select_related("department", "user").first()
        if not doc:
            raise ValueError("Valid doctor_id is required.")
        complaint = str(args.get("chief_complaint", "OPD Consultation"))[:255]
        summary = f"Register OPD visit for {p.full_name} ({p.patient_id}) with {doc} ({doc.department.name})."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="opd_registration", summary=summary, payload={"patient": p.pk, "doctor": doc.pk, "department": doc.department_id, "chief_complaint": complaint})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_admit_patient(user, args, conversation=None):
        from doctors.models import Doctor
        from wards.models import Bed

        p = _resolve_patient(user, args.get("patient_id"))
        doc = Doctor.objects.filter(pk=args.get("doctor_id")).select_related("department", "user").first()
        if not doc:
            raise ValueError("Valid doctor_id is required.")
        bed = None
        if args.get("bed_id"):
            bed = Bed.objects.filter(pk=args["bed_id"], status="available").first()
            if not bed:
                raise ValueError("Selected bed is not available.")
        summary = f"Admit {p.full_name} ({p.patient_id}) under {doc}" + (f" to bed {bed.bed_number}" if bed else "") + "."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="admit_patient", summary=summary, payload={"patient": p.pk, "doctor": doc.pk, "department": doc.department_id, "bed": bed.pk if bed else None, "reason": str(args.get("reason", ""))[:255]})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_initiate_discharge(user, args, conversation=None):
        from admissions.models import Admission

        adm = Admission.objects.filter(Q(pk=args.get("admission_id")) if str(args.get("admission_id", "")).isdigit() else Q(admission_no__iexact=str(args.get("admission_id", "")))).select_related("patient").first()
        if not adm:
            raise ValueError("Valid admission_id or admission_no is required.")
        summary = f"Initiate discharge request for {adm.patient.full_name} ({adm.admission_no})."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="initiate_discharge", summary=summary, payload={"admission": adm.pk, "remarks": str(args.get("remarks", ""))[:255]})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_create_lab_order(user, args, conversation=None):
        from doctors.models import Doctor
        from laboratory.models import LabTest

        p = _resolve_patient(user, args.get("patient_id"))
        test_q = str(args.get("test_name", "")).strip()
        test = LabTest.objects.filter(Q(code__iexact=test_q) | Q(name__icontains=test_q), is_active=True).first()
        if not test:
            raise ValueError(f"Lab test '{test_q}' not found.")
        doc = Doctor.objects.filter(pk=args.get("doctor_id")).first() if args.get("doctor_id") else getattr(user, "doctor_profile", None)
        summary = f"Order lab test '{test.name}' (₹{test.price}) for {p.full_name} ({p.patient_id})."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="create_lab_order", summary=summary, payload={"patient": p.pk, "test": test.pk, "doctor": doc.pk if doc else None, "priority": args.get("priority", "routine")})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_create_radiology_order(user, args, conversation=None):
        from doctors.models import Doctor
        from radiology.models import RadiologyStudy

        p = _resolve_patient(user, args.get("patient_id"))
        study_q = str(args.get("study_name", "")).strip()
        study = RadiologyStudy.objects.filter(Q(code__iexact=study_q) | Q(name__icontains=study_q), is_active=True).first()
        if not study:
            raise ValueError(f"Radiology study '{study_q}' not found.")
        doc = Doctor.objects.filter(pk=args.get("doctor_id")).first() if args.get("doctor_id") else getattr(user, "doctor_profile", None)
        summary = f"Order radiology study '{study.name}' ({study.modality}) for {p.full_name} ({p.patient_id})."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="create_radiology_order", summary=summary, payload={"patient": p.pk, "study": study.pk, "doctor": doc.pk if doc else None, "priority": args.get("priority", "routine")})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_generate_invoice(user, args, conversation=None):
        p = _resolve_patient(user, args.get("patient_id"))
        desc = str(args.get("description", "")).strip()
        amount = args.get("unit_price")
        if not desc or amount is None or Decimal(str(amount)) <= 0:
            raise ValueError("description and positive unit_price are required.")
        qty = int(args.get("quantity", 1))
        inv_type = args.get("invoice_type", "opd")
        summary = f"Generate {inv_type.upper()} invoice for {p.full_name} ({p.patient_id}): {desc} x{qty} @ ₹{amount}."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="generate_invoice", summary=summary, payload={"patient": p.pk, "invoice_type": inv_type, "description": desc, "quantity": qty, "unit_price": str(amount), "category": args.get("category", "consultation"), "hsn_sac": args.get("hsn_sac", "999312")})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_record_payment(user, args, conversation=None):
        from billing.models import Invoice

        inv_key = str(args.get("invoice_number", "")).strip()
        inv = Invoice.objects.filter(invoice_number__iexact=inv_key).select_related("patient").first()
        if not inv:
            raise ValueError(f"Invoice '{inv_key}' not found.")
        amount = Decimal(str(args.get("amount", inv.balance_due)))
        if amount <= 0 or amount > inv.balance_due:
            raise ValueError(f"Payment amount must be between 0.01 and balance due (₹{inv.balance_due}).")
        method = args.get("method", "cash")
        summary = f"Record ₹{amount} ({method}) payment for invoice {inv.invoice_number} ({inv.patient.full_name})."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="record_payment", summary=summary, payload={"invoice": inv.pk, "patient": inv.patient_id, "amount": str(amount), "method": method, "reference": str(args.get("reference", ""))[:80]})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_register_emergency(user, args, conversation=None):
        complaint = str(args.get("chief_complaint", "")).strip()
        if not complaint:
            raise ValueError("chief_complaint is required.")
        p = _resolve_patient(user, args["patient_id"]) if args.get("patient_id") else None
        triage = args.get("triage_level", "urgent")
        name = p.full_name if p else (args.get("unidentified_name") or "Unidentified Patient")
        summary = f"Register emergency case ({triage}) for {name}: {complaint}."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="register_emergency", summary=summary, payload={"patient": p.pk if p else None, "unidentified_name": "" if p else name, "chief_complaint": complaint, "triage_level": triage, "arrival_mode": args.get("arrival_mode", "walk_in")})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}

    @staticmethod
    def propose_notify_staff(user, args, conversation=None):
        from accounts.models import User

        target_role = args.get("role", "")
        title = str(args.get("title", "")).strip()
        message = str(args.get("message", "")).strip()
        if not (title and message):
            raise ValueError("title and message are required.")
        count = User.objects.filter(is_active=True, role=target_role).count() if target_role else User.objects.filter(is_active=True).exclude(role=Role.PATIENT).count()
        summary = f"Send notification '{title}' to {count} staff user(s)" + (f" (role: {target_role})" if target_role else "") + "."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="notify_staff", summary=summary, payload={"role": target_role, "title": title[:120], "message": message[:500]})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}
