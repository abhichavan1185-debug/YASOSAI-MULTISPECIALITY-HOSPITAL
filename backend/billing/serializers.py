from rest_framework import serializers

from core.serializers import BaseModelSerializer
from .models import (
    CreditNote,
    HospitalSettings,
    InsuranceClaim,
    InsuranceCompany,
    Invoice,
    InvoiceItem,
    Payment,
    RefundRequest,
    ServiceCharge,
    TaxConfiguration,
)
from .services import BillingService, InsuranceClaimService, RefundService


class HospitalSettingsSerializer(BaseModelSerializer):
    class Meta:
        model = HospitalSettings
        fields = "__all__"
        read_only_fields = ["created_at", "updated_at"]


class TaxConfigurationSerializer(BaseModelSerializer):
    class Meta:
        model = TaxConfiguration
        fields = "__all__"
        read_only_fields = ["created_at", "updated_at"]


class ServiceChargeSerializer(BaseModelSerializer):
    class Meta:
        model = ServiceCharge
        fields = "__all__"
        read_only_fields = []


class InvoiceItemSerializer(BaseModelSerializer):
    class Meta:
        model = InvoiceItem
        fields = "__all__"
        read_only_fields = [
            "line_total", "taxable_amount", "cgst_rate", "cgst_amount",
            "sgst_rate", "sgst_amount", "igst_rate", "igst_amount",
            "total_tax", "amount", "source_type", "source_id",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        BillingService.validate_item(attrs, self.instance)
        return attrs


class PaymentSerializer(BaseModelSerializer):
    class Meta:
        model = Payment
        fields = "__all__"
        read_only_fields = ["receipt_number", "received_by", "verified_by", "verified_at"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        BillingService.validate_payment(attrs, self.instance)
        return attrs


class CreditNoteSerializer(BaseModelSerializer):
    class Meta:
        model = CreditNote
        fields = "__all__"
        read_only_fields = ["credit_note_number", "created_by", "created_at"]


class InsuranceCompanySerializer(BaseModelSerializer):
    class Meta:
        model = InsuranceCompany
        fields = "__all__"
        read_only_fields = ["created_at", "updated_at"]


class InsuranceClaimSerializer(BaseModelSerializer):
    class Meta:
        model = InsuranceClaim
        fields = "__all__"
        read_only_fields = [
            "claim_number", "status", "approved_amount", "settled_amount",
            "submitted_at", "reviewed_at", "settled_at", "created_by", "reviewed_by",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        InsuranceClaimService.validate(attrs, self.instance)
        return attrs


class RefundRequestSerializer(BaseModelSerializer):
    class Meta:
        model = RefundRequest
        fields = "__all__"
        read_only_fields = [
            "refund_number", "status", "requested_by", "approved_by",
            "approved_at", "processed_payment", "review_notes",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        RefundService.validate_request(attrs, self.instance)
        return attrs


class InvoiceSerializer(BaseModelSerializer):
    items = InvoiceItemSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    credit_notes = CreditNoteSerializer(many=True, read_only=True)
    insurance_claims = InsuranceClaimSerializer(many=True, read_only=True)
    invoice_date = serializers.DateField(required=False)
    due_date = serializers.DateField(required=False)

    class Meta:
        model = Invoice
        fields = "__all__"
        read_only_fields = [
            "invoice_number", "subtotal", "total_taxable_amount",
            "total_cgst", "total_sgst", "total_igst", "total_tax",
            "tax_amount", "total_exempt_amount", "round_off",
            "total_amount", "amount_paid", "balance_due",
            "created_by", "status", "hospital_name",
            "hospital_address", "hospital_gstin",
        ]

    def to_representation(self, instance):
        import datetime
        if hasattr(instance, "invoice_date") and isinstance(instance.invoice_date, datetime.datetime):
            instance.invoice_date = instance.invoice_date.date()
        if hasattr(instance, "due_date") and isinstance(instance.due_date, datetime.datetime):
            instance.due_date = instance.due_date.date()
        return super().to_representation(instance)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        BillingService.validate_invoice(attrs, self.instance)
        return attrs
