from django.http import Http404
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService
from core.pdf import PDFBuilder
from core.permissions import RoleAccessPermission
from doctors.models import Doctor
from opd.models import OPDVisit
from patients.models import Patient

from .models import LabOrder, LabResult
from .serializers import LabOrderSerializer, LabResultSerializer
from .services import LabService


class LabOrderBase(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.LAB_TECHNICIAN,)
    read_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.PATIENT)

    def get_order(self, request, pk):
        qs = LabOrder.objects.select_related("patient", "doctor__user").prefetch_related("items__test__parameters")
        if request.user.role == Role.PATIENT:
            qs = qs.filter(patient__user=request.user, status="verified")
        try:
            return qs.get(pk=pk)
        except LabOrder.DoesNotExist:
            raise Http404

    def out(self, order, request):
        return Response(LabOrderSerializer(order, context={"request": request}).data)


class LabOrderPlaceAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST, Role.LAB_TECHNICIAN)

    def post(self, request):
        d = request.data
        try:
            patient = Patient.objects.get(pk=d.get("patient"))
        except (Patient.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"patient": "A valid patient is required."})
        doctor = Doctor.objects.filter(pk=d.get("doctor")).first() if d.get("doctor") else getattr(request.user, "doctor_profile", None)
        visit = OPDVisit.objects.filter(pk=d.get("opd_visit"), patient=patient).first() if d.get("opd_visit") else None
        admission = patient.admissions.filter(pk=d.get("admission")).first() if d.get("admission") else None
        tests = d.get("tests") or []
        if not isinstance(tests, list):
            raise serializers.ValidationError({"tests": "Provide a list of test ids."})
        order = LabService.place_order(patient=patient, test_ids=tests, user=request.user, doctor=doctor, opd_visit=visit,
                                       admission=admission, priority=d.get("priority", "routine"), notes=d.get("clinical_notes", ""))
        AuditService.log(request, "lab_order", "LabOrder", order.pk)
        return Response(LabOrderSerializer(order, context={"request": request}).data, status=201)


class LabOrderCollectSampleAPIView(LabOrderBase):
    write_roles = Role.ADMINS + (Role.LAB_TECHNICIAN, Role.NURSE)

    def post(self, request, pk):
        order = self.get_order(request, pk)
        LabService.collect_sample(order, request.user, request.data.get("sample_type", ""), request.data.get("notes", ""))
        order.refresh_from_db()
        return self.out(order, request)


class LabOrderAssignAPIView(LabOrderBase):
    def post(self, request, pk):
        from accounts.models import User

        order = self.get_order(request, pk)
        try:
            tech = User.objects.get(pk=request.data.get("technician"), role=Role.LAB_TECHNICIAN)
        except (User.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"technician": "Select a laboratory technician."})
        order.assigned_to = tech
        order.save(update_fields=["assigned_to", "updated_at"])
        return self.out(order, request)


class LabOrderResultsAPIView(LabOrderBase):
    def get(self, request, pk):
        order = self.get_order(request, pk)
        results = LabResult.objects.filter(order_item__order=order).select_related("parameter", "order_item__test")
        return Response({"order": LabOrderSerializer(order, context={"request": request}).data,
                         "parameters": [{"order_item": i.pk, "test": i.test.name, "parameters": [
                             {"id": p.pk, "name": p.name, "unit": p.unit, "ref_low": p.ref_low, "ref_high": p.ref_high, "reference_text": p.reference_text}
                             for p in i.test.parameters.all()]} for i in order.items.all()],
                         "results": LabResultSerializer(results, many=True, context={"request": request}).data})

    def post(self, request, pk):
        rows = request.data.get("results")
        if not isinstance(rows, list) or not rows:
            raise serializers.ValidationError({"results": "Provide a non-empty list of results."})
        order = LabService.enter_results(self.get_order(request, pk), rows, request.user)
        AuditService.log(request, "lab_results_entered", "LabOrder", order.pk)
        return self.out(order, request)


class LabOrderVerifyAPIView(LabOrderBase):
    def post(self, request, pk):
        order = LabService.verify(self.get_order(request, pk), request.user)
        AuditService.log(request, "lab_verified", "LabOrder", order.pk)
        return self.out(order, request)


class LabOrderPDFAPIView(LabOrderBase):
    def get(self, request, pk):
        order = self.get_order(request, pk)
        if order.status != "verified":
            raise serializers.ValidationError("A PDF report is only available once results are verified.")
        AuditService.log(request, "lab_pdf", "LabOrder", order.pk)
        p = order.patient
        pdf = PDFBuilder(f"Laboratory Report — {order.order_number}")
        pdf.key_values([("Patient", f"{p.full_name} ({p.patient_id})"), ("Age / Sex", f"{p.age} / {p.get_gender_display()}"),
                        ("Referred by", str(order.doctor) if order.doctor else "—"), ("Ordered", order.created_at.strftime("%d %b %Y %H:%M"))])
        results = LabResult.objects.filter(order_item__order=order).select_related("parameter", "order_item__test")
        by_test = {}
        for r in results:
            by_test.setdefault(r.order_item.test.name, []).append(r)
        for test, rows in by_test.items():
            pdf.heading(test)
            pdf.table(["Parameter", "Result", "Unit", "Reference", "Flag"],
                      [[r.parameter.name, r.value, r.parameter.unit,
                        r.parameter.reference_text or (f"{r.parameter.ref_low or ''} – {r.parameter.ref_high or ''}"), r.flag.upper() if r.flag != "n/a" else ""] for r in rows],
                      col_widths=[55 * 2.83, 30 * 2.83, 25 * 2.83, 40 * 2.83, 20 * 2.83], flag_col=4)
        pdf.note("Electronically generated report. Values flagged HIGH/LOW/CRITICAL are outside the configured reference range; clinical interpretation rests with the treating doctor.")
        return pdf.response(f"{order.order_number}.pdf")
