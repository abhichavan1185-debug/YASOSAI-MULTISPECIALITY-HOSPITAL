from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .services import PharmacyService
from . import models
from .serializers import MedicineSerializer, MedicineBatchSerializer, PrescriptionSerializer, PrescriptionItemSerializer, DispenseSerializer, DispenseItemSerializer, MedicineReturnSerializer


class MedicineCollectionAPIView(ModelCollectionAPIView):
    model = models.Medicine
    serializer_class = MedicineSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.INVENTORY_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.PHARMACIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class MedicineDetailAPIView(ModelDetailAPIView):
    model = models.Medicine
    serializer_class = MedicineSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.INVENTORY_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.PHARMACIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class MedicineBatchCollectionAPIView(ModelCollectionAPIView):
    model = models.MedicineBatch
    serializer_class = MedicineBatchSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.PHARMACIST, Role.INVENTORY_MANAGER, Role.NURSE, Role.DOCTOR)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.PHARMACIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class MedicineBatchDetailAPIView(ModelDetailAPIView):
    model = models.MedicineBatch
    serializer_class = MedicineBatchSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.PHARMACIST, Role.INVENTORY_MANAGER, Role.NURSE, Role.DOCTOR)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.PHARMACIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class PrescriptionCollectionAPIView(ModelCollectionAPIView):
    model = models.Prescription
    serializer_class = PrescriptionSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class PrescriptionDetailAPIView(ModelDetailAPIView):
    model = models.Prescription
    serializer_class = PrescriptionSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class PrescriptionItemCollectionAPIView(ModelCollectionAPIView):
    model = models.PrescriptionItem
    serializer_class = PrescriptionItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'prescription__patient'


class PrescriptionItemDetailAPIView(ModelDetailAPIView):
    model = models.PrescriptionItem
    serializer_class = PrescriptionItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'prescription__patient'


class DispenseCollectionAPIView(ModelCollectionAPIView):
    model = models.Dispense
    serializer_class = DispenseSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = ()
    delete_roles = ()
    patient_field = 'patient'
    http_method_names = ["get", "head", "options"]


class DispenseDetailAPIView(ModelDetailAPIView):
    model = models.Dispense
    serializer_class = DispenseSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = ()
    delete_roles = ()
    patient_field = 'patient'
    http_method_names = ["get", "head", "options"]


class DispenseItemCollectionAPIView(ModelCollectionAPIView):
    model = models.DispenseItem
    serializer_class = DispenseItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = ()
    delete_roles = ()
    patient_field = 'dispense__patient'
    http_method_names = ["get", "head", "options"]


class DispenseItemDetailAPIView(ModelDetailAPIView):
    model = models.DispenseItem
    serializer_class = DispenseItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = ()
    delete_roles = ()
    patient_field = 'dispense__patient'
    http_method_names = ["get", "head", "options"]


class MedicineReturnCollectionAPIView(ModelCollectionAPIView):
    model = models.MedicineReturn
    serializer_class = MedicineReturnSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]


class MedicineReturnDetailAPIView(ModelDetailAPIView):
    model = models.MedicineReturn
    serializer_class = MedicineReturnSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PHARMACIST, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]
