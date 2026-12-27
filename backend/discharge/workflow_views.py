from django.http import Http404
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from admissions.models import Admission
from core.audit import AuditService
from core.permissions import RoleAccessPermission

from .models import DischargeRequest
from .pdf import HospitalDischargeSummaryPDF
from .serializers import DischargeRequestSerializer, DischargeSummarySerializer
from .services import DischargeService


class DischargeBase(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE)
    read_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.RECEPTIONIST, Role.PATIENT)

    def get_request(self, request, pk):
        qs = DischargeRequest.objects.select_related(
            "admission__patient",
            "admission__attending_doctor__user",
            "admission__department",
            "admission__bed__ward",
            "approved_by",
            "requested_by",
            "summary__prepared_by",
        )
        if request.user.role == Role.PATIENT:
            qs = qs.filter(admission__patient__user=request.user, status="completed")
        try:
            return qs.get(pk=pk)
        except DischargeRequest.DoesNotExist:
            raise Http404

    def out(self, req, request):
        req.refresh_from_db()
        return Response(DischargeRequestSerializer(req, context={"request": request}).data)


class DischargeInitiateAPIView(DischargeBase):
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE)

    def post(self, request):
        try:
            adm = Admission.objects.get(pk=request.data.get("admission"))
        except (Admission.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"admission": "A valid admission is required."})
        req = DischargeService.initiate(adm, request.user, request.data.get("remarks", ""))
        AuditService.log(request, "discharge_initiate", "DischargeRequest", req.pk)
        return Response(DischargeRequestSerializer(req, context={"request": request}).data, status=201)


class DischargeSummaryUpsertAPIView(DischargeBase):
    write_roles = Role.ADMINS + (Role.DOCTOR,)

    def get(self, request, pk):
        req = self.get_request(request, pk)
        summary = getattr(req, "summary", None)
        if not summary:
            return Response({
                "request": req.pk,
                "patient_name": req.admission.patient.full_name,
                "patient_id": req.admission.patient.patient_id,
                "admission_no": req.admission.admission_no,
                "final_diagnosis": req.admission.provisional_diagnosis or "",
                "treatment_summary": req.admission.reason or "",
                "medication_summary": "",
                "discharge_instructions": "",
                "condition_at_discharge": "improved",
                "follow_up_date": None,
                "follow_up_notes": "",
                "exists": False,
            })
        data = DischargeSummarySerializer(summary, context={"request": request}).data
        data["exists"] = True
        data["patient_name"] = req.admission.patient.full_name
        data["patient_id"] = req.admission.patient.patient_id
        data["admission_no"] = req.admission.admission_no
        return Response(data)

    def post(self, request, pk):
        req = self.get_request(request, pk)
        summary = DischargeService.upsert_summary(req, request.data, request.user)
        AuditService.log(request, "discharge_summary_saved", "DischargeSummary", summary.pk)
        return Response(DischargeSummarySerializer(summary, context={"request": request}).data)


class DischargeApproveAPIView(DischargeBase):
    write_roles = Role.ADMINS + (Role.DOCTOR,)

    def post(self, request, pk):
        req = DischargeService.approve(self.get_request(request, pk), request.user)
        AuditService.log(request, "discharge_approve", "DischargeRequest", req.pk)
        return self.out(req, request)


class DischargeClearBillingAPIView(DischargeBase):
    write_roles = Role.ADMINS + (Role.BILLING_EXECUTIVE,)

    def post(self, request, pk):
        req = DischargeService.clear_billing(
            self.get_request(request, pk), request.user, bool(request.data.get("force")), request.data.get("reason", "")
        )
        AuditService.log(request, "discharge_billing_cleared", "DischargeRequest", req.pk, detail={"forced": bool(request.data.get("force"))})
        return self.out(req, request)


class DischargeCompleteAPIView(DischargeBase):
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE)

    def post(self, request, pk):
        req = DischargeService.complete(self.get_request(request, pk), request.user)
        AuditService.log(request, "discharge_complete", "DischargeRequest", req.pk)
        return self.out(req, request)


class DischargeFinalizeAPIView(DischargeBase):
    write_roles = Role.ADMINS + (Role.BILLING_EXECUTIVE, Role.DOCTOR, Role.NURSE)

    def post(self, request, pk):
        req = DischargeService.finalize(
            self.get_request(request, pk), request.user, bool(request.data.get("force")), request.data.get("reason", "")
        )
        AuditService.log(request, "discharge_finalize", "DischargeRequest", req.pk, detail={"forced": bool(request.data.get("force"))})
        return self.out(req, request)


class DischargeSummaryPDFAPIView(DischargeBase):
    def get(self, request, pk):
        req = self.get_request(request, pk)
        AuditService.log(request, "discharge_pdf", "DischargeRequest", req.pk)
        download = request.query_params.get("download") in ("1", "true", "yes")
        return HospitalDischargeSummaryPDF(req).render(download=download)
