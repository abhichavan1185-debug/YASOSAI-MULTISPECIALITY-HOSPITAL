from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from . import models
from .serializers import DischargeRequestSerializer, DischargeSummarySerializer


class DischargeRequestCollectionAPIView(ModelCollectionAPIView):
    model = models.DischargeRequest
    serializer_class = DischargeRequestSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.RECEPTIONIST, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = "admission__patient"

    def perform_create(self, serializer):
        adm = serializer.validated_data["admission"]
        if adm.status == "admitted":
            adm.status = "discharge_initiated"
            adm.save(update_fields=["status", "updated_at"])
        return serializer.save(requested_by=self.request.user)


class DischargeRequestDetailAPIView(ModelDetailAPIView):
    model = models.DischargeRequest
    serializer_class = DischargeRequestSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.RECEPTIONIST, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = "admission__patient"


class DischargeSummaryCollectionAPIView(ModelCollectionAPIView):
    model = models.DischargeSummary
    serializer_class = DischargeSummarySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.RECEPTIONIST, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = "request__admission__patient"

    def perform_create(self, serializer):
        return serializer.save(prepared_by=self.request.user)


class DischargeSummaryDetailAPIView(ModelDetailAPIView):
    model = models.DischargeSummary
    serializer_class = DischargeSummarySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.RECEPTIONIST, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = "request__admission__patient"
