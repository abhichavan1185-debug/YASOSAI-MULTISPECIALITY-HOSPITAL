from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .services import AdmissionService
from . import models
from .serializers import AdmissionSerializer, BedHistorySerializer


class AdmissionCollectionAPIView(ModelCollectionAPIView):
    model = models.Admission
    serializer_class = AdmissionSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PHARMACIST, Role.LAB_TECHNICIAN, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'

    def perform_create(self, serializer):
        return AdmissionService.admit(serializer, self.request.user)


class AdmissionDetailAPIView(ModelDetailAPIView):
    model = models.Admission
    serializer_class = AdmissionSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PHARMACIST, Role.LAB_TECHNICIAN, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class BedHistoryCollectionAPIView(ModelCollectionAPIView):
    model = models.BedHistory
    serializer_class = BedHistorySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PHARMACIST, Role.LAB_TECHNICIAN, Role.PATIENT)
    write_roles = ()
    delete_roles = ()
    patient_field = 'admission__patient'
    http_method_names = ["get", "head", "options"]


class BedHistoryDetailAPIView(ModelDetailAPIView):
    model = models.BedHistory
    serializer_class = BedHistorySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PHARMACIST, Role.LAB_TECHNICIAN, Role.PATIENT)
    write_roles = ()
    delete_roles = ()
    patient_field = 'admission__patient'
    http_method_names = ["get", "head", "options"]
