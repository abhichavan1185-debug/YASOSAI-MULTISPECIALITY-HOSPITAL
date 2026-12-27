from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .services import OPDService
from . import models
from .serializers import OPDVisitSerializer, OPDVitalsSerializer, ConsultationSerializer, InvestigationRequestSerializer


class OPDVisitCollectionAPIView(ModelCollectionAPIView):
    model = models.OPDVisit
    serializer_class = OPDVisitSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'

    def perform_create(self, serializer):
        return OPDService.register(serializer, self.request.user)


class OPDVisitDetailAPIView(ModelDetailAPIView):
    model = models.OPDVisit
    serializer_class = OPDVisitSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class OPDVitalsCollectionAPIView(ModelCollectionAPIView):
    model = models.OPDVitals
    serializer_class = OPDVitalsSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'visit__patient'


class OPDVitalsDetailAPIView(ModelDetailAPIView):
    model = models.OPDVitals
    serializer_class = OPDVitalsSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'visit__patient'


class ConsultationCollectionAPIView(ModelCollectionAPIView):
    model = models.Consultation
    serializer_class = ConsultationSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'visit__patient'


class ConsultationDetailAPIView(ModelDetailAPIView):
    model = models.Consultation
    serializer_class = ConsultationSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'visit__patient'


class InvestigationRequestCollectionAPIView(ModelCollectionAPIView):
    model = models.InvestigationRequest
    serializer_class = InvestigationRequestSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'visit__patient'


class InvestigationRequestDetailAPIView(ModelDetailAPIView):
    model = models.InvestigationRequest
    serializer_class = InvestigationRequestSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'visit__patient'
