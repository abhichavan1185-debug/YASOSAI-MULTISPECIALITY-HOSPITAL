from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .services import LabService
from . import models
from .serializers import LabTestSerializer, LabTestParameterSerializer, LabOrderSerializer, LabOrderItemSerializer, LabSampleSerializer, LabResultSerializer


class LabTestCollectionAPIView(ModelCollectionAPIView):
    model = models.LabTest
    serializer_class = LabTestSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class LabTestDetailAPIView(ModelDetailAPIView):
    model = models.LabTest
    serializer_class = LabTestSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class LabTestParameterCollectionAPIView(ModelCollectionAPIView):
    model = models.LabTestParameter
    serializer_class = LabTestParameterSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class LabTestParameterDetailAPIView(ModelDetailAPIView):
    model = models.LabTestParameter
    serializer_class = LabTestParameterSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class LabOrderCollectionAPIView(ModelCollectionAPIView):
    model = models.LabOrder
    serializer_class = LabOrderSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class LabOrderDetailAPIView(ModelDetailAPIView):
    model = models.LabOrder
    serializer_class = LabOrderSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class LabOrderItemCollectionAPIView(ModelCollectionAPIView):
    model = models.LabOrderItem
    serializer_class = LabOrderItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order__patient'


class LabOrderItemDetailAPIView(ModelDetailAPIView):
    model = models.LabOrderItem
    serializer_class = LabOrderItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order__patient'


class LabSampleCollectionAPIView(ModelCollectionAPIView):
    model = models.LabSample
    serializer_class = LabSampleSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order__patient'


class LabSampleDetailAPIView(ModelDetailAPIView):
    model = models.LabSample
    serializer_class = LabSampleSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order__patient'


class LabResultCollectionAPIView(ModelCollectionAPIView):
    model = models.LabResult
    serializer_class = LabResultSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order_item__order__patient'


class LabResultDetailAPIView(ModelDetailAPIView):
    model = models.LabResult
    serializer_class = LabResultSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.LAB_TECHNICIAN, Role.RECEPTIONIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.LAB_TECHNICIAN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'order_item__order__patient'
