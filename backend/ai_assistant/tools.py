"""Authorised backend tools the AI agent may call. The LLM never touches the database or SQL directly."""
import json
from datetime import date, timedelta

from django.db.models import Count, F, Sum
from django.utils import timezone

from accounts.roles import Role

from .action_tools import ExtendedToolHandlers
from .models import AIAuditLog, PendingAction
from .rag import KnowledgeService


class Tool:
    def __init__(self, name, description, roles, handler, parameters=None, sensitive=False):
        self.name, self.description, self.roles, self.handler = name, description, roles, handler
        self.parameters = parameters or {"type": "object", "properties": {}}
        self.sensitive = sensitive

    def allowed_for(self, user):
        return user.role == Role.SUPER_ADMIN or user.is_superuser or user.role in self.roles

    def spec(self):
        return {"type": "function", "function": {"name": self.name, "description": self.description, "parameters": self.parameters}}


def _date(args, key="date"):
    try:
        return date.fromisoformat(args[key]) if args.get(key) else timezone.localdate()
    except ValueError:
        raise ValueError(f"{key} must be YYYY-MM-DD")


class ToolHandlers:
    @staticmethod
    def patients_registered(user, args):
        from patients.models import Patient
        d = _date(args)
        return {"date": d.isoformat(), "count": Patient.objects.filter(created_at__date=d).count()}

    @staticmethod
    def admitted_patients_count(user, args):
        from admissions.models import Admission
        return {"count": Admission.objects.exclude(status="discharged").count()}

    @staticmethod
    def available_beds(user, args):
        from wards.models import Bed
        qs = Bed.objects.filter(status="available").select_related("ward")
        if args.get("ward_type"):
            qs = qs.filter(ward__ward_type=args["ward_type"])
        wards = {}
        for b in qs:
            wards.setdefault(b.ward.name, []).append(b.bed_number)
        return {"total_available": qs.count(), "wards": [{"ward": w, "beds": beds} for w, beds in wards.items()]}

    @staticmethod
    def doctors_available_today(user, args):
        from appointments.services import AppointmentService
        from doctors.models import Doctor
        d = _date(args)
        out = []
        for doc in Doctor.objects.filter(is_available=True).select_related("user", "department").prefetch_related("schedules"):
            if args.get("department") and args["department"].lower() not in doc.department.name.lower():
                continue
            scheds = [s for s in doc.schedules.all() if s.weekday == d.weekday() and s.is_active]
            if not scheds or AppointmentService.on_leave(doc, d):
                continue
            free = sum(1 for s in AppointmentService.available_slots(doc, d) if s["available"])
            out.append({"id": doc.pk, "name": str(doc), "department": doc.department.name,
                        "hours": ", ".join(f"{s.start_time:%H:%M}-{s.end_time:%H:%M}" for s in scheds), "free_slots": free})
        return {"date": d.isoformat(), "doctors": out}

    @staticmethod
    def pending_lab_reports(user, args):
        from laboratory.models import LabOrder
        qs = LabOrder.objects.exclude(status__in=["verified", "cancelled"])
        return {"count": qs.count(), "by_status": {r["status"]: r["c"] for r in qs.values("status").annotate(c=Count("id"))},
                "stat_priority": qs.filter(priority="stat").count()}

    @staticmethod
    def low_stock_medicines(user, args):
        from pharmacy.services import PharmacyService
        return {"items": PharmacyService.low_stock()}

    @staticmethod
    def revenue_summary(user, args):
        from reports.services import ReportService
        today = timezone.localdate()
        try:
            end = date.fromisoformat(args["to"]) if args.get("to") else today
            start = date.fromisoformat(args["from"]) if args.get("from") else end
        except ValueError:
            raise ValueError("from/to must be YYYY-MM-DD")
        s = ReportService.revenue(start, end)["summary"]
        return {"from": start.isoformat(), "to": end.isoformat(), **{k: s[k] for k in ("billed", "collected", "refunded", "net_collected")}}

    @staticmethod
    def pending_appointments(user, args):
        from appointments.models import Appointment
        d = _date(args)
        qs = Appointment.objects.filter(appointment_date=d, status__in=["scheduled", "confirmed"]).select_related("patient", "doctor__user")
        if user.role == Role.DOCTOR and hasattr(user, "doctor_profile"):
            qs = qs.filter(doctor=user.doctor_profile)
        return {"date": d.isoformat(), "count": qs.count(),
                "appointments": [{"id": a.pk, "time": a.start_time.strftime("%H:%M"), "patient": a.patient.full_name, "doctor": str(a.doctor), "status": a.status} for a in qs[:30]]}

    @staticmethod
    def appointment_slots(user, args):
        from appointments.services import AppointmentService
        from doctors.models import Doctor
        doc = Doctor.objects.filter(pk=args.get("doctor_id")).first()
        if not doc:
            raise ValueError("Unknown doctor_id")
        d = _date(args)
        return {"doctor": str(doc), "date": d.isoformat(), "free_slots": [s["start_time"][:5] + "-" + s["end_time"][:5] for s in AppointmentService.available_slots(doc, d) if s["available"]]}

    @staticmethod
    def search_hospital_policies(user, args):
        q = (args.get("query") or "").strip()
        if not q:
            raise ValueError("query is required")
        return {"matches": KnowledgeService.search(q)}

    @staticmethod
    def patient_summary(user, args):
        from admissions.models import Admission
        from laboratory.models import LabResult
        from opd.models import OPDVisit
        from patients.models import Allergy, MedicalHistoryEntry, Patient
        p = Patient.objects.filter(patient_id=str(args.get("patient_id", "")).upper()).first()
        if not p:
            raise ValueError("No patient with that ID")
        adm = Admission.objects.filter(patient=p).exclude(status="discharged").select_related("bed__ward", "attending_doctor__user").first()
        visits = OPDVisit.objects.filter(patient=p).select_related("department", "consultation").order_by("-visit_date")[:5]
        abnormal = LabResult.objects.filter(order_item__order__patient=p, order_item__order__status="verified").exclude(flag__in=["normal", "n/a"]).select_related("parameter").order_by("-created_at")[:5]
        return {"patient": {"patient_id": p.patient_id, "name": p.full_name, "age": p.age, "gender": p.gender, "blood_group": p.blood_group},
                "allergies": list(Allergy.objects.filter(patient=p).values("allergen", "severity")),
                "history": list(MedicalHistoryEntry.objects.filter(patient=p).values("kind", "condition")),
                "current_admission": f"{adm.admission_no} in {adm.bed} under {adm.attending_doctor}" if adm and adm.bed else (adm.admission_no if adm else None),
                "recent_visits": [{"date": v.visit_date.isoformat(), "department": v.department.name, "diagnosis": getattr(getattr(v, 'consultation', None), "diagnosis", "")} for v in visits],
                "abnormal_results": [{"parameter": r.parameter.name, "value": r.value, "flag": r.flag} for r in abnormal]}

    @staticmethod
    def operational_report(user, args):
        from reports.services import DashboardService, ReportService
        return {"cards": DashboardService._admin(user), "occupancy_percent": ReportService.occupancy()["summary"]["occupancy_percent"]}

    @staticmethod
    def propose_book_appointment(user, args, conversation=None):
        from appointments.services import AppointmentService
        from doctors.models import Doctor
        from patients.models import Patient
        if user.role == Role.PATIENT:
            patient = getattr(user, "patient_profile", None)
        else:
            patient = Patient.objects.filter(patient_id=str(args.get("patient_id", "")).upper()).first()
        doc = Doctor.objects.filter(pk=args.get("doctor_id")).select_related("department", "user").first()
        if not patient or not doc:
            raise ValueError("A valid patient and doctor are required")
        d = _date(args)
        start, end = str(args.get("start_time", ""))[:5], str(args.get("end_time", ""))[:5]
        slot = [s for s in AppointmentService.available_slots(doc, d) if s["start_time"][:5] == start and s["end_time"][:5] == end and s["available"]]
        if not slot:
            raise ValueError("That slot is not available")
        summary = f"Book {patient.full_name} ({patient.patient_id}) with {doc} on {d} at {start}-{end}."
        action = PendingAction.objects.create(user=user, conversation=conversation, action_type="book_appointment", summary=summary,
                                              payload={"patient": patient.pk, "doctor": doc.pk, "department": doc.department_id, "date": d.isoformat(),
                                                       "start_time": start + ":00", "end_time": end + ":00", "reason": args.get("reason", "")[:255]})
        return {"pending_action_id": action.pk, "summary": summary, "requires_confirmation": True}


class ToolRegistry:
    A = Role.ADMINS
    TOOLS = [
        Tool("patients_registered", "Count patients registered on a date (default today).", A + (Role.RECEPTIONIST,), ToolHandlers.patients_registered,
             {"type": "object", "properties": {"date": {"type": "string", "description": "YYYY-MM-DD"}}}),
        Tool("admitted_patients_count", "Number of patients currently admitted (IPD).", A + (Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST), ToolHandlers.admitted_patients_count),
        Tool("available_beds", "List currently available beds grouped by ward.", A + (Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST), ToolHandlers.available_beds,
             {"type": "object", "properties": {"ward_type": {"type": "string"}}}),
        Tool("doctors_available_today", "Doctors with a schedule (not on leave) on a date, with free slot counts.", Role.ALL, ToolHandlers.doctors_available_today,
             {"type": "object", "properties": {"date": {"type": "string"}, "department": {"type": "string"}}}),
        Tool("pending_lab_reports", "Count of laboratory orders not yet verified, by status.", A + (Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN), ToolHandlers.pending_lab_reports),
        Tool("low_stock_medicines", "Medicines at or below reorder level (non-expired stock).", A + (Role.PHARMACIST, Role.INVENTORY_MANAGER), ToolHandlers.low_stock_medicines),
        Tool("revenue_summary", "Billing and collection totals for a date range (default today).", A + Role.FINANCE, ToolHandlers.revenue_summary,
             {"type": "object", "properties": {"from": {"type": "string"}, "to": {"type": "string"}}}),
        Tool("pending_appointments", "Scheduled/confirmed appointments on a date (doctors see only their own).", A + (Role.RECEPTIONIST, Role.DOCTOR), ToolHandlers.pending_appointments,
             {"type": "object", "properties": {"date": {"type": "string"}}}),
        Tool("appointment_slots", "Free appointment slots for a doctor on a date.", Role.ALL, ToolHandlers.appointment_slots,
             {"type": "object", "properties": {"doctor_id": {"type": "integer"}, "date": {"type": "string"}}, "required": ["doctor_id"]}),
        Tool("search_hospital_policies", "Search the hospital policy / SOP knowledge base (RAG).", Role.ALL, ToolHandlers.search_hospital_policies,
             {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}),
        Tool("patient_summary", "Read-only summary of a patient's record by patient ID (e.g. YH2026000001). Audited.", A + (Role.DOCTOR, Role.NURSE), ToolHandlers.patient_summary,
             {"type": "object", "properties": {"patient_id": {"type": "string"}}, "required": ["patient_id"]}),
        Tool("operational_report", "Hospital-wide operational snapshot for administrators.", A, ToolHandlers.operational_report),
        Tool("propose_book_appointment", "Propose an appointment booking. Does NOT book: creates a pending action the human must confirm.",
             A + (Role.RECEPTIONIST, Role.DOCTOR, Role.PATIENT), ToolHandlers.propose_book_appointment,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "doctor_id": {"type": "integer"}, "date": {"type": "string"},
                                               "start_time": {"type": "string"}, "end_time": {"type": "string"}, "reason": {"type": "string"}},
              "required": ["doctor_id", "date", "start_time", "end_time"]}, sensitive=True),
        # ---- Extended Read Tools ----
        Tool("search_patients", "Search patients by name, phone, or patient_id (e.g. YH2026000001). Patients see only themselves.",
             Role.ALL, ExtendedToolHandlers.search_patients,
             {"type": "object", "properties": {"query": {"type": "string"}}}),
        Tool("list_doctors", "Search doctors by name, department, or specialization with fees.",
             Role.ALL, ExtendedToolHandlers.list_doctors,
             {"type": "object", "properties": {"query": {"type": "string"}, "department": {"type": "string"}}}),
        Tool("opd_queue", "View OPD queue/visits for a date (default today), optionally filtered by doctor_id or status.",
             A + (Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE), ExtendedToolHandlers.opd_queue,
             {"type": "object", "properties": {"date": {"type": "string"}, "doctor_id": {"type": "integer"}, "status": {"type": "string"}}}),
        Tool("patient_appointments", "View appointments for a patient (patients see only their own).",
             Role.ALL, ExtendedToolHandlers.patient_appointments,
             {"type": "object", "properties": {"patient_id": {"type": "string"}}}),
        Tool("admission_details", "View IPD admission records and bed assignments.",
             A + (Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST, Role.PATIENT), ExtendedToolHandlers.admission_details,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "active_only": {"type": "boolean"}}}),
        Tool("discharge_status", "Check discharge request status and approvals.",
             A + (Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT), ExtendedToolHandlers.discharge_status,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "status": {"type": "string"}}}),
        Tool("invoice_details", "Get invoice details, line items, GST breakdown, and balance due.",
             A + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT), ExtendedToolHandlers.invoice_details,
             {"type": "object", "properties": {"invoice_number": {"type": "string"}, "invoice_id": {"type": "integer"}, "patient_id": {"type": "string"}}}),
        Tool("pending_invoices", "List unpaid or partially paid invoices with total balance due.",
             A + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT), ExtendedToolHandlers.pending_invoices,
             {"type": "object", "properties": {"patient_id": {"type": "string"}}}),
        Tool("explain_lab_report", "Retrieve actual laboratory test results, units, reference ranges, and flags for a patient or order.",
             A + (Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.PATIENT), ExtendedToolHandlers.explain_lab_report,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "order_number": {"type": "string"}}}),
        Tool("radiology_reports", "Retrieve radiology orders, modalities, findings, and impressions.",
             A + (Role.DOCTOR, Role.NURSE, Role.PATIENT), ExtendedToolHandlers.radiology_reports,
             {"type": "object", "properties": {"patient_id": {"type": "string"}}}),
        Tool("search_medicines", "Search pharmacy medicines, prices, and available non-expired batch stock.",
             A + (Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.INVENTORY_MANAGER), ExtendedToolHandlers.search_medicines,
             {"type": "object", "properties": {"query": {"type": "string"}}}),
        Tool("inventory_status", "Check hospital inventory items, stock quantities, and low-stock items.",
             A + (Role.INVENTORY_MANAGER, Role.PHARMACIST), ExtendedToolHandlers.inventory_status,
             {"type": "object", "properties": {"query": {"type": "string"}, "low_stock_only": {"type": "boolean"}}}),
        Tool("nursing_tasks", "View active nursing assignments, scheduled medications, and care plans.",
             A + (Role.DOCTOR, Role.NURSE), ExtendedToolHandlers.nursing_tasks),
        Tool("emergency_cases", "View active emergency department cases and triage levels.",
             A + (Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST), ExtendedToolHandlers.emergency_cases),
        Tool("ot_schedule", "View Operation Theatre rooms and scheduled surgeries for a date (default today).",
             A + (Role.DOCTOR, Role.NURSE), ExtendedToolHandlers.ot_schedule,
             {"type": "object", "properties": {"date": {"type": "string"}}}),
        Tool("staff_directory", "View hospital departments and active staff directory.",
             Role.STAFF, ExtendedToolHandlers.staff_directory,
             {"type": "object", "properties": {"query": {"type": "string"}}}),
        Tool("hospital_reports", "Generate hospital revenue, bed occupancy, OPD, and appointment analytics for a date range.",
             A + Role.FINANCE, ExtendedToolHandlers.hospital_reports,
             {"type": "object", "properties": {"from": {"type": "string"}, "to": {"type": "string"}}}),
        Tool("software_workflow_help", "Explain how YASOSAI Hospital software modules and workflows operate (discharge, billing, opd, overview).",
             Role.ALL, ExtendedToolHandlers.software_workflow_help,
             {"type": "object", "properties": {"topic": {"type": "string"}}}),
        # ---- Controlled Write Proposal Tools (Require Human Confirmation) ----
        Tool("propose_register_patient", "Propose registering a new patient (checks duplicates, requires human confirmation).",
             A + (Role.RECEPTIONIST, Role.NURSE), ExtendedToolHandlers.propose_register_patient,
             {"type": "object", "properties": {"first_name": {"type": "string"}, "last_name": {"type": "string"}, "phone": {"type": "string"}, "gender": {"type": "string", "enum": ["male", "female", "other"]}, "date_of_birth": {"type": "string", "description": "YYYY-MM-DD"}, "blood_group": {"type": "string"}, "city": {"type": "string"}, "address_line": {"type": "string"}}, "required": ["first_name", "phone", "gender", "date_of_birth"]}, sensitive=True),
        Tool("propose_cancel_appointment", "Propose cancelling an appointment (requires confirmation).",
             A + (Role.RECEPTIONIST, Role.DOCTOR, Role.PATIENT), ExtendedToolHandlers.propose_cancel_appointment,
             {"type": "object", "properties": {"appointment_id": {"type": "integer"}, "reason": {"type": "string"}}, "required": ["appointment_id"]}, sensitive=True),
        Tool("propose_reschedule_appointment", "Propose rescheduling an appointment (requires confirmation).",
             A + (Role.RECEPTIONIST, Role.DOCTOR, Role.PATIENT), ExtendedToolHandlers.propose_reschedule_appointment,
             {"type": "object", "properties": {"appointment_id": {"type": "integer"}, "date": {"type": "string"}, "start_time": {"type": "string"}, "end_time": {"type": "string"}}, "required": ["appointment_id", "date", "start_time", "end_time"]}, sensitive=True),
        Tool("propose_opd_registration", "Propose registering an OPD visit with auto token (requires confirmation).",
             A + (Role.RECEPTIONIST, Role.NURSE, Role.DOCTOR), ExtendedToolHandlers.propose_opd_registration,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "doctor_id": {"type": "integer"}, "chief_complaint": {"type": "string"}}, "required": ["patient_id", "doctor_id"]}, sensitive=True),
        Tool("propose_admit_patient", "Propose admitting a patient to IPD/ward bed (requires confirmation).",
             A + (Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE), ExtendedToolHandlers.propose_admit_patient,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "doctor_id": {"type": "integer"}, "bed_id": {"type": "integer"}, "reason": {"type": "string"}}, "required": ["patient_id", "doctor_id"]}, sensitive=True),
        Tool("propose_initiate_discharge", "Propose initiating a discharge request for an admission (requires confirmation).",
             A + (Role.DOCTOR, Role.NURSE), ExtendedToolHandlers.propose_initiate_discharge,
             {"type": "object", "properties": {"admission_id": {"type": "string"}, "remarks": {"type": "string"}}, "required": ["admission_id"]}, sensitive=True),
        Tool("propose_create_lab_order", "Propose creating a laboratory test order for a patient (requires confirmation).",
             A + (Role.DOCTOR, Role.NURSE), ExtendedToolHandlers.propose_create_lab_order,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "test_name": {"type": "string"}, "doctor_id": {"type": "integer"}, "priority": {"type": "string", "enum": ["routine", "urgent", "stat"]}}, "required": ["patient_id", "test_name"]}, sensitive=True),
        Tool("propose_create_radiology_order", "Propose creating a radiology imaging order for a patient (requires confirmation).",
             A + (Role.DOCTOR, Role.NURSE), ExtendedToolHandlers.propose_create_radiology_order,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "study_name": {"type": "string"}, "doctor_id": {"type": "integer"}, "priority": {"type": "string", "enum": ["routine", "urgent", "stat"]}}, "required": ["patient_id", "study_name"]}, sensitive=True),
        Tool("propose_generate_invoice", "Propose generating an invoice with Indian GST for a patient (requires confirmation).",
             A + Role.FINANCE + (Role.RECEPTIONIST,), ExtendedToolHandlers.propose_generate_invoice,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "invoice_type": {"type": "string"}, "description": {"type": "string"}, "quantity": {"type": "integer"}, "unit_price": {"type": "number"}, "category": {"type": "string"}, "hsn_sac": {"type": "string"}}, "required": ["patient_id", "description", "unit_price"]}, sensitive=True),
        Tool("propose_record_payment", "Propose recording a payment against an invoice (requires confirmation).",
             A + Role.FINANCE + (Role.RECEPTIONIST,), ExtendedToolHandlers.propose_record_payment,
             {"type": "object", "properties": {"invoice_number": {"type": "string"}, "amount": {"type": "number"}, "method": {"type": "string", "enum": ["cash", "card", "upi", "bank_transfer", "cheque", "insurance"]}, "reference": {"type": "string"}}, "required": ["invoice_number", "amount"]}, sensitive=True),
        Tool("propose_register_emergency", "Propose registering an emergency department case (requires confirmation).",
             A + (Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST), ExtendedToolHandlers.propose_register_emergency,
             {"type": "object", "properties": {"patient_id": {"type": "string"}, "unidentified_name": {"type": "string"}, "chief_complaint": {"type": "string"}, "triage_level": {"type": "string", "enum": ["resuscitation", "emergent", "urgent", "less_urgent", "non_urgent"]}, "arrival_mode": {"type": "string"}}, "required": ["chief_complaint"]}, sensitive=True),
        Tool("propose_notify_staff", "Propose sending an in-app notification to staff (requires confirmation).",
             A + (Role.DOCTOR, Role.NURSE), ExtendedToolHandlers.propose_notify_staff,
             {"type": "object", "properties": {"role": {"type": "string"}, "title": {"type": "string"}, "message": {"type": "string"}}, "required": ["title", "message"]}, sensitive=True),
    ]
    BY_NAME = {t.name: t for t in TOOLS}

    @classmethod
    def specs_for(cls, user):
        return [t.spec() for t in cls.TOOLS if t.allowed_for(user)]

    @classmethod
    def execute(cls, user, name, args, conversation=None):
        tool = cls.BY_NAME.get(name)
        if tool is None:
            AIAuditLog.objects.create(user=user, conversation=conversation, event="tool_denied", tool_name=name, arguments=args, allowed=False, result_summary="unknown tool")
            return {"error": "Unknown tool."}
        if not tool.allowed_for(user):
            AIAuditLog.objects.create(user=user, conversation=conversation, event="tool_denied", tool_name=name, arguments=args, allowed=False, result_summary="role not permitted")
            return {"error": f"Your role is not permitted to use '{name}'."}
        try:
            result = tool.handler(user, args, conversation) if tool.sensitive else tool.handler(user, args)
            summary = json.dumps(result, default=str)[:300]
            error = None
        except ValueError as exc:
            result, error = {"error": str(exc)}, str(exc)
            summary = f"error: {exc}"
        AIAuditLog.objects.create(user=user, conversation=conversation, event="tool_call", tool_name=name,
                                  arguments={k: v for k, v in args.items()} if isinstance(args, dict) else {}, allowed=True, result_summary=summary[:300])
        if name == "patient_summary" and not error:
            from core.audit import AuditService
            AuditService.log(None, "ai_read_record", "Patient", args.get("patient_id", ""), detail={"via": "ai_assistant"}, user=user)
        return result
