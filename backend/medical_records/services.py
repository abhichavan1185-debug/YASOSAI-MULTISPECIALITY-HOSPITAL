from django.utils import timezone

from .models import MedicalRecord


class MedicalRecordService:
    """Single place other modules use to add entries to the patient's electronic record."""

    @staticmethod
    def log(patient, record_type, title, summary="", doctor=None, source_app="", source_id="", user=None):
        return MedicalRecord.objects.create(
            patient=patient, doctor=doctor, record_type=record_type, title=title[:200], summary=summary,
            source_app=source_app, source_id=str(source_id), created_by=user, recorded_at=timezone.now(),
        )


class TimelineService:
    """Builds a unified chronological view of a patient's record from the live module tables."""

    @staticmethod
    def build(patient):
        from admissions.models import Admission
        from laboratory.models import LabOrder
        from opd.models import OPDVisit
        from pharmacy.models import Prescription
        from radiology.models import RadiologyOrder

        events = []
        for v in OPDVisit.objects.filter(patient=patient).select_related("doctor__user", "department", "consultation"):
            c = getattr(v, "consultation", None)
            events.append({"at": v.created_at, "kind": "opd_visit", "title": f"OPD visit — {v.department.name}",
                           "detail": (c.diagnosis if c else v.chief_complaint) or "", "doctor": str(v.doctor), "ref": f"opd/visits/{v.pk}"})
        for a in Admission.objects.filter(patient=patient).select_related("attending_doctor__user", "department"):
            events.append({"at": a.admitted_at, "kind": "admission", "title": f"Admission {a.admission_no} ({a.get_status_display()})",
                           "detail": a.provisional_diagnosis, "doctor": str(a.attending_doctor), "ref": f"admissions/admissions/{a.pk}"})
        for o in LabOrder.objects.filter(patient=patient).prefetch_related("items__test"):
            tests = ", ".join(i.test.name for i in o.items.all())
            events.append({"at": o.created_at, "kind": "laboratory", "title": f"Lab order {o.order_number} ({o.get_status_display()})", "detail": tests, "doctor": "", "ref": f"laboratory/lab-orders/{o.pk}"})
        for r in RadiologyOrder.objects.filter(patient=patient).select_related("study"):
            events.append({"at": r.created_at, "kind": "radiology", "title": f"{r.study.name} ({r.get_status_display()})", "detail": r.clinical_information, "doctor": "", "ref": f"radiology/radiology-orders/{r.pk}"})
        for p in Prescription.objects.filter(patient=patient).select_related("doctor__user").prefetch_related("items__medicine"):
            meds = ", ".join(i.medicine.brand_name for i in p.items.all())
            events.append({"at": p.created_at, "kind": "prescription", "title": f"Prescription {p.rx_number}", "detail": meds, "doctor": str(p.doctor), "ref": f"pharmacy/prescriptions/{p.pk}"})
        for m in MedicalRecord.objects.filter(patient=patient).select_related("doctor__user"):
            events.append({"at": m.recorded_at, "kind": m.record_type, "title": m.title, "detail": m.summary[:300], "doctor": str(m.doctor) if m.doctor else "", "ref": f"medical_records/medical-records/{m.pk}"})
        events.sort(key=lambda e: e["at"], reverse=True)
        return events
