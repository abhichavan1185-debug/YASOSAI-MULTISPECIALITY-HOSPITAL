from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from . import models
from .serializers import RadiologyStudySerializer, RadiologyOrderSerializer, RadiologyReportSerializer, RadiologyImageSerializer


class RadiologyStudyCollectionAPIView(ModelCollectionAPIView):
    model = models.RadiologyStudy
    serializer_class = RadiologyStudySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class RadiologyStudyDetailAPIView(ModelDetailAPIView):
    model = models.RadiologyStudy
    serializer_class = RadiologyStudySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class RadiologyOrderCollectionAPIView(ModelCollectionAPIView):
    model = models.RadiologyOrder
    serializer_class = RadiologyOrderSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class RadiologyOrderDetailAPIView(ModelDetailAPIView):
    model = models.RadiologyOrder
    serializer_class = RadiologyOrderSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class RadiologyReportCollectionAPIView(ModelCollectionAPIView):
    model = models.RadiologyReport
    serializer_class = RadiologyReportSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order__patient'


class RadiologyReportDetailAPIView(ModelDetailAPIView):
    model = models.RadiologyReport
    serializer_class = RadiologyReportSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order__patient'


class RadiologyImageCollectionAPIView(ModelCollectionAPIView):
    model = models.RadiologyImage
    serializer_class = RadiologyImageSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order__patient'


class RadiologyImageDetailAPIView(ModelDetailAPIView):
    model = models.RadiologyImage
    serializer_class = RadiologyImageSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order__patient'
