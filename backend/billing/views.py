from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.permissions import RoleAccessPermission
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from . import models
from .serializers import (
    CreditNoteSerializer,
    HospitalSettingsSerializer,
    InsuranceClaimSerializer,
    InsuranceCompanySerializer,
    InvoiceItemSerializer,
    InvoiceSerializer,
    PaymentSerializer,
    RefundRequestSerializer,
    ServiceChargeSerializer,
    TaxConfigurationSerializer,
)
from .services import BillingService


class HospitalSettingsAPIView(APIView):
    """Retrieves and updates the singleton hospital profile & GST configuration."""
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    read_roles = Role.ALL
    write_roles = Role.ADMINS

    def get(self, request):
        settings_obj = models.HospitalSettings.get_settings()
        return Response(HospitalSettingsSerializer(settings_obj).data)

    def put(self, request):
        settings_obj = models.HospitalSettings.get_settings()
        serializer = HospitalSettingsSerializer(settings_obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        return self.put(request)


class TaxConfigurationCollectionAPIView(ModelCollectionAPIView):
    model = models.TaxConfiguration
    serializer_class = TaxConfigurationSerializer
    read_roles = Role.ALL
    write_roles = Role.ADMINS + (Role.ACCOUNTANT,)
    delete_roles = Role.ADMINS


class TaxConfigurationDetailAPIView(ModelDetailAPIView):
    model = models.TaxConfiguration
    serializer_class = TaxConfigurationSerializer
    read_roles = Role.ALL
    write_roles = Role.ADMINS + (Role.ACCOUNTANT,)
    delete_roles = Role.ADMINS


class ServiceChargeCollectionAPIView(ModelCollectionAPIView):
    model = models.ServiceCharge
    serializer_class = ServiceChargeSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.DOCTOR)
    write_roles = Role.ADMINS + (Role.ACCOUNTANT,)
    delete_roles = Role.ADMINS


class ServiceChargeDetailAPIView(ModelDetailAPIView):
    model = models.ServiceCharge
    serializer_class = ServiceChargeSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.DOCTOR)
    write_roles = Role.ADMINS + (Role.ACCOUNTANT,)
    delete_roles = Role.ADMINS


class InvoiceCollectionAPIView(ModelCollectionAPIView):
    model = models.Invoice
    serializer_class = InvoiceSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    delete_roles = Role.ADMINS
    patient_field = "patient"

    def perform_create(self, serializer):
        return serializer.save(created_by=self.request.user)


class InvoiceDetailAPIView(ModelDetailAPIView):
    model = models.Invoice
    serializer_class = InvoiceSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    delete_roles = Role.ADMINS
    patient_field = "patient"

    def perform_update(self, serializer):
        return BillingService.update_invoice(serializer)


class InvoiceItemCollectionAPIView(ModelCollectionAPIView):
    model = models.InvoiceItem
    serializer_class = InvoiceItemSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    delete_roles = Role.ADMINS
    patient_field = "invoice__patient"

    def perform_create(self, serializer):
        return BillingService.add_item(serializer)


class InvoiceItemDetailAPIView(ModelDetailAPIView):
    model = models.InvoiceItem
    serializer_class = InvoiceItemSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    delete_roles = Role.ADMINS
    patient_field = "invoice__patient"

    def perform_update(self, serializer):
        return BillingService.update_item(serializer)


class PaymentCollectionAPIView(ModelCollectionAPIView):
    model = models.Payment
    serializer_class = PaymentSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    delete_roles = (Role.SUPER_ADMIN,)
    patient_field = "patient"

    def perform_create(self, serializer):
        return BillingService.record_payment(serializer, self.request.user)


class PaymentDetailAPIView(ModelDetailAPIView):
    model = models.Payment
    serializer_class = PaymentSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    delete_roles = (Role.SUPER_ADMIN,)
    patient_field = "patient"


class CreditNoteCollectionAPIView(ModelCollectionAPIView):
    model = models.CreditNote
    serializer_class = CreditNoteSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.PATIENT,)
    write_roles = Role.ADMINS + Role.FINANCE
    delete_roles = (Role.SUPER_ADMIN,)
    patient_field = "patient"


class CreditNoteDetailAPIView(ModelDetailAPIView):
    model = models.CreditNote
    serializer_class = CreditNoteSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.PATIENT,)
    write_roles = Role.ADMINS + Role.FINANCE
    delete_roles = (Role.SUPER_ADMIN,)
    patient_field = "patient"


class InsuranceCompanyCollectionAPIView(ModelCollectionAPIView):
    model = models.InsuranceCompany
    serializer_class = InsuranceCompanySerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS + Role.FINANCE
    delete_roles = Role.ADMINS


class InsuranceCompanyDetailAPIView(ModelDetailAPIView):
    model = models.InsuranceCompany
    serializer_class = InsuranceCompanySerializer
    read_roles = Role.STAFF
    write_roles = Role.ADMINS + Role.FINANCE
    delete_roles = Role.ADMINS


class InsuranceClaimCollectionAPIView(ModelCollectionAPIView):
    model = models.InsuranceClaim
    serializer_class = InsuranceClaimSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    delete_roles = Role.ADMINS
    patient_field = "patient"

    def perform_create(self, serializer):
        return serializer.save(created_by=self.request.user)


class InsuranceClaimDetailAPIView(ModelDetailAPIView):
    model = models.InsuranceClaim
    serializer_class = InsuranceClaimSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    delete_roles = Role.ADMINS
    patient_field = "patient"


class RefundRequestCollectionAPIView(ModelCollectionAPIView):
    model = models.RefundRequest
    serializer_class = RefundRequestSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    delete_roles = (Role.SUPER_ADMIN,)
    patient_field = "patient"

    def perform_create(self, serializer):
        return serializer.save(requested_by=self.request.user)


class RefundRequestDetailAPIView(ModelDetailAPIView):
    model = models.RefundRequest
    serializer_class = RefundRequestSerializer
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT)
    write_roles = Role.ADMINS + Role.FINANCE
    delete_roles = (Role.SUPER_ADMIN,)
    patient_field = "patient"
