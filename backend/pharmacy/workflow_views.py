from django.http import Http404
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService
from core.permissions import RoleAccessPermission
from doctors.models import Doctor
from patients.models import Patient

from .models import Dispense, Prescription
from .serializers import DispenseSerializer, MedicineReturnSerializer, PrescriptionItemSerializer, PrescriptionSerializer
from .services import PharmacyService


class PrescriptionIssueAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.DOCTOR,)

    def post(self, request):
        d = request.data
        try:
            patient = Patient.objects.get(pk=d.get("patient"))
        except (Patient.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"patient": "A valid patient is required."})
        doctor = getattr(request.user, "doctor_profile", None) or Doctor.objects.filter(pk=d.get("doctor")).first()
        if doctor is None:
            raise serializers.ValidationError({"doctor": "A prescribing doctor is required."})
        from opd.models import OPDVisit
        visit = OPDVisit.objects.filter(pk=d.get("opd_visit"), patient=patient).first() if d.get("opd_visit") else None
        admission = patient.admissions.filter(pk=d.get("admission")).first() if d.get("admission") else None
        rx, warnings = PharmacyService.issue_prescription(
            patient=patient, doctor=doctor, items=d.get("items") or [], user=request.user, opd_visit=visit, admission=admission,
            notes=d.get("notes", ""), override_allergy=bool(d.get("override_allergy")))
        AuditService.log(request, "prescription_issue", "Prescription", rx.pk, detail={"allergy_override": bool(warnings)})
        data = PrescriptionSerializer(rx, context={"request": request}).data
        data["items"] = PrescriptionItemSerializer(rx.items.select_related("medicine"), many=True, context={"request": request}).data
        data["allergy_warnings_overridden"] = warnings
        return Response(data, status=201)


class PrescriptionDetailFullAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    read_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.PATIENT)

    def get(self, request, pk):
        qs = Prescription.objects.select_related("patient", "doctor__user")
        if request.user.role == Role.PATIENT:
            qs = qs.filter(patient__user=request.user)
        try:
            rx = qs.get(pk=pk)
        except Prescription.DoesNotExist:
            raise Http404
        data = PrescriptionSerializer(rx, context={"request": request}).data
        data["items"] = PrescriptionItemSerializer(rx.items.select_related("medicine"), many=True, context={"request": request}).data
        return Response(data)


class DispenseCreateAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.PHARMACIST,)

    def post(self, request):
        d = request.data
        prescription = None
        if d.get("prescription"):
            try:
                prescription = Prescription.objects.select_related("patient").get(pk=d["prescription"])
            except (Prescription.DoesNotExist, ValueError, TypeError):
                raise serializers.ValidationError({"prescription": "Unknown prescription."})
            if prescription.status in ("cancelled", "dispensed"):
                raise serializers.ValidationError({"prescription": f"Prescription is {prescription.status}."})
            patient = prescription.patient
        else:
            try:
                patient = Patient.objects.get(pk=d.get("patient"))
            except (Patient.DoesNotExist, ValueError, TypeError):
                raise serializers.ValidationError({"patient": "A valid patient is required for over-the-counter sales."})
        admission = prescription.admission if prescription else None
        dispense = PharmacyService.dispense(patient=patient, lines=d.get("lines") or [], user=request.user, prescription=prescription, admission=admission)
        AuditService.log(request, "dispense", "Dispense", dispense.pk)
        return Response(DispenseSerializer(dispense, context={"request": request}).data, status=201)


class MedicineReturnCreateAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.PHARMACIST,)

    def post(self, request):
        d = request.data
        try:
            ret = PharmacyService.return_item(dispense_item=d.get("dispense_item"), quantity=int(d.get("quantity") or 0),
                                              reason=d.get("reason", ""), restock=bool(d.get("restock", True)), user=request.user)
        except Exception as exc:  # DispenseItem.DoesNotExist or bad ids
            if isinstance(exc, serializers.ValidationError):
                raise
            raise serializers.ValidationError({"dispense_item": "Unknown dispense item."})
        AuditService.log(request, "medicine_return", "MedicineReturn", ret.pk)
        return Response(MedicineReturnSerializer(ret, context={"request": request}).data, status=201)


class StockAlertsAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    read_roles = Role.ADMINS + (Role.PHARMACIST, Role.INVENTORY_MANAGER, Role.DOCTOR, Role.NURSE)

    def get(self, request):
        days = int(request.query_params.get("expiry_days", 60))
        return Response({"low_stock": PharmacyService.low_stock(), "expiring": PharmacyService.expiring(days)})
