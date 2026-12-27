from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db.models import Count, Sum
from django.http import Http404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from admissions.models import Admission
from appointments.models import Appointment
from core.audit import AuditService
from core.pdf import PDFBuilder
from core.permissions import RoleAccessPermission
from opd.models import OPDVisit
from patients.models import Patient
from pharmacy.models import Dispense

from .models import (
    CreditNote,
    HospitalSettings,
    InsuranceClaim,
    Invoice,
    Payment,
    RefundRequest,
    ServiceCharge,
)
from .pdf import HospitalInvoicePDF
from .serializers import (
    CreditNoteSerializer,
    InsuranceClaimSerializer,
    InvoiceSerializer,
    PaymentSerializer,
    RefundRequestSerializer,
)
from .services import BillingService, InsuranceClaimService, RefundService

ZERO = Decimal("0.00")


class BillingBase(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)
    read_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST, Role.PATIENT, Role.DOCTOR)

    def get_invoice(self, request, pk):
        qs = Invoice.objects.select_related(
            "patient", "doctor__user", "department", "admission", "opd_visit", "appointment"
        ).prefetch_related("items", "payments", "credit_notes", "insurance_claims")
        if request.user.role == Role.PATIENT:
            qs = qs.filter(patient__user=request.user)
        try:
            return qs.get(pk=pk)
        except Invoice.DoesNotExist:
            raise Http404

    def out(self, invoice, request):
        invoice.refresh_from_db()
        return Response(InvoiceSerializer(invoice, context={"request": request}).data)


class GenerateOPDInvoiceAPIView(BillingBase):
    def post(self, request):
        try:
            visit = OPDVisit.objects.select_related("patient", "doctor__user", "department", "appointment").get(
                pk=request.data.get("opd_visit")
            )
        except (OPDVisit.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"opd_visit": "A valid OPD visit is required."})
        inv = BillingService.generate_opd_invoice(visit, request.user)
        AuditService.log(request, "invoice_generate_opd", "Invoice", inv.pk)
        return self.out(inv, request)


class GenerateIPDInvoiceAPIView(BillingBase):
    def post(self, request):
        try:
            adm = Admission.objects.select_related("patient", "attending_doctor__user", "department").get(
                pk=request.data.get("admission")
            )
        except (Admission.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"admission": "A valid admission is required."})
        inv = BillingService.generate_ipd_invoice(adm, request.user)
        AuditService.log(request, "invoice_generate_ipd", "Invoice", inv.pk)
        return self.out(inv, request)


class GeneratePharmacyInvoiceAPIView(BillingBase):
    def post(self, request):
        try:
            dispense = Dispense.objects.select_related("patient", "admission", "prescription").prefetch_related(
                "items__medicine"
            ).get(pk=request.data.get("dispense"))
        except (Dispense.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"dispense": "A valid pharmacy dispense record is required."})
        inv = BillingService.attach_dispense(dispense, request.user)
        AuditService.log(request, "invoice_generate_pharmacy", "Invoice", inv.pk)
        return self.out(inv, request)


class GenerateDischargeInvoiceAPIView(BillingBase):
    def post(self, request):
        try:
            adm = Admission.objects.select_related("patient", "attending_doctor__user", "department").get(
                pk=request.data.get("admission")
            )
        except (Admission.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"admission": "A valid admission is required."})
        inv = BillingService.generate_discharge_invoice(adm, request.user)
        AuditService.log(request, "invoice_generate_discharge", "Invoice", inv.pk)
        return self.out(inv, request)


class AddCatalogueItemAPIView(BillingBase):
    def post(self, request, pk):
        inv = self.get_invoice(request, pk)
        try:
            sc = ServiceCharge.objects.select_related("tax_configuration").get(pk=request.data.get("service_charge"))
        except (ServiceCharge.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"service_charge": "A valid service charge is required."})
        qty = request.data.get("quantity", 1)
        disc = request.data.get("discount_amount", 0)
        item = BillingService.add_catalogue_item(inv, sc, qty, disc)
        AuditService.log(request, "invoice_add_catalogue_item", "InvoiceItem", item.pk, detail={"invoice": inv.pk})
        return self.out(inv, request)


class InvoiceIssueAPIView(BillingBase):
    def post(self, request, pk):
        inv = self.get_invoice(request, pk)
        BillingService.issue(inv)
        AuditService.log(request, "invoice_issue", "Invoice", inv.pk)
        return self.out(inv, request)


class InvoiceCancelAPIView(BillingBase):
    write_roles = Role.ADMINS + Role.FINANCE

    def post(self, request, pk):
        inv = BillingService.cancel(self.get_invoice(request, pk), request.data.get("reason", ""))
        AuditService.log(request, "invoice_cancel", "Invoice", inv.pk)
        return self.out(inv, request)


class ApplyAdvanceAPIView(BillingBase):
    def post(self, request, pk):
        try:
            amount = Decimal(str(request.data.get("amount")))
        except (InvalidOperation, TypeError):
            raise serializers.ValidationError({"amount": "A valid positive amount is required."})
        payment = BillingService.apply_advance(self.get_invoice(request, pk), amount, request.user)
        AuditService.log(request, "advance_applied", "Payment", payment.pk)
        return Response(PaymentSerializer(payment, context={"request": request}).data, status=201)


class VerifyPaymentAPIView(BillingBase):
    write_roles = Role.ADMINS + Role.FINANCE

    def post(self, request, pk):
        try:
            payment = Payment.objects.get(pk=pk)
        except Payment.DoesNotExist:
            raise Http404
        payment = BillingService.verify_payment(
            payment, request.data.get("verification_status"), request.user, request.data.get("reference")
        )
        AuditService.log(request, "payment_verified", "Payment", payment.pk, detail={"status": payment.verification_status})
        return Response(PaymentSerializer(payment, context={"request": request}).data)


class AdvanceBalanceAPIView(BillingBase):
    def get(self, request, patient_id):
        qs = Patient.objects.all()
        if request.user.role == Role.PATIENT:
            qs = qs.filter(user=request.user)
        try:
            patient = qs.get(pk=patient_id)
        except Patient.DoesNotExist:
            raise Http404
        return Response({"patient": patient.pk, "advance_balance": str(BillingService.advance_balance(patient))})


class IssueCreditNoteAPIView(BillingBase):
    write_roles = Role.ADMINS + Role.FINANCE

    def post(self, request, pk):
        inv = self.get_invoice(request, pk)
        try:
            amount = Decimal(str(request.data.get("amount")))
        except (InvalidOperation, TypeError):
            raise serializers.ValidationError({"amount": "A valid positive amount is required."})
        reason = request.data.get("reason", "Billing correction / fee waiver")
        cn = BillingService.issue_credit_note(inv, amount, reason, request.user)
        AuditService.log(request, "credit_note_issued", "CreditNote", cn.pk)
        return Response(CreditNoteSerializer(cn).data, status=201)


class InvoicePDFAPIView(BillingBase):
    def get(self, request, pk):
        inv = self.get_invoice(request, pk)
        AuditService.log(request, "invoice_pdf_download", "Invoice", inv.pk)
        pdf = HospitalInvoicePDF(inv)
        return pdf.render()


class ReceiptPDFAPIView(BillingBase):
    def get(self, request, pk):
        qs = Payment.objects.select_related("patient", "invoice")
        if request.user.role == Role.PATIENT:
            qs = qs.filter(patient__user=request.user)
        try:
            pay = qs.get(pk=pk)
        except Payment.DoesNotExist:
            raise Http404

        hs = HospitalSettings.get_settings()
        AuditService.log(request, "receipt_pdf_download", "Payment", pay.pk)

        pdf = PDFBuilder(f"PAYMENT RECEIPT — {pay.receipt_number}")
        pdf.key_values([
            ("Hospital", f"{hs.name}, {hs.location}"),
            ("GSTIN", hs.gstin or "Exempt Healthcare"),
            ("Receipt Number", pay.receipt_number),
            ("Payment Date", pay.paid_at.strftime("%d %b %Y %H:%M")),
            ("Patient Name", f"{pay.patient.full_name} ({pay.patient.patient_id})"),
            ("Payment Type", pay.get_payment_type_display()),
            ("Payment Method", pay.get_method_display()),
            ("Verification", pay.get_verification_status_display()),
            ("Transaction Ref", pay.reference or "—"),
            ("Invoice No", pay.invoice.invoice_number if pay.invoice else "Advance Deposit"),
            ("Amount Paid", f"₹ {pay.amount:.2f}"),
        ])
        pdf.note("This is an official computer-generated receipt from YASOSAI MULTISPECIALITY HOSPITAL, Nanded.")
        return pdf.response(f"{pay.receipt_number}.pdf")


class InsuranceClaimActionBase(BillingBase):
    write_roles = Role.ADMINS + Role.FINANCE

    def get_claim(self, pk):
        try:
            return InsuranceClaim.objects.select_related("patient", "invoice", "insurance_company").get(pk=pk)
        except InsuranceClaim.DoesNotExist:
            raise Http404


class InsuranceClaimSubmitAPIView(InsuranceClaimActionBase):
    write_roles = Role.ADMINS + Role.FINANCE + (Role.RECEPTIONIST,)

    def post(self, request, pk):
        claim = InsuranceClaimService.submit(self.get_claim(pk), request.user)
        AuditService.log(request, "insurance_claim_submitted", "InsuranceClaim", claim.pk)
        return Response(InsuranceClaimSerializer(claim, context={"request": request}).data)


class InsuranceClaimReviewAPIView(InsuranceClaimActionBase):
    def post(self, request, pk):
        claim = InsuranceClaimService.review(self.get_claim(pk), request.user)
        AuditService.log(request, "insurance_claim_reviewed", "InsuranceClaim", claim.pk)
        return Response(InsuranceClaimSerializer(claim, context={"request": request}).data)


class InsuranceClaimApproveAPIView(InsuranceClaimActionBase):
    def post(self, request, pk):
        claim = self.get_claim(pk)
        amt = request.data.get("approved_amount", claim.claim_amount)
        claim = InsuranceClaimService.approve(claim, amt, request.data.get("remarks", ""), request.user)
        AuditService.log(request, "insurance_claim_approved", "InsuranceClaim", claim.pk, detail={"approved": str(claim.approved_amount)})
        return Response(InsuranceClaimSerializer(claim, context={"request": request}).data)


class InsuranceClaimRejectAPIView(InsuranceClaimActionBase):
    def post(self, request, pk):
        claim = InsuranceClaimService.reject(self.get_claim(pk), request.data.get("remarks", ""), request.user)
        AuditService.log(request, "insurance_claim_rejected", "InsuranceClaim", claim.pk)
        return Response(InsuranceClaimSerializer(claim, context={"request": request}).data)


class InsuranceClaimSettleAPIView(InsuranceClaimActionBase):
    def post(self, request, pk):
        claim = self.get_claim(pk)
        amt = request.data.get("settled_amount", claim.approved_amount)
        claim = InsuranceClaimService.settle(claim, amt, request.data.get("reference", ""), request.user)
        AuditService.log(request, "insurance_claim_settled", "InsuranceClaim", claim.pk, detail={"settled": str(claim.settled_amount)})
        return Response(InsuranceClaimSerializer(claim, context={"request": request}).data)


class RefundRequestActionBase(BillingBase):
    write_roles = Role.ADMINS + Role.FINANCE

    def get_refund(self, pk):
        try:
            return RefundRequest.objects.select_related("patient", "invoice").get(pk=pk)
        except RefundRequest.DoesNotExist:
            raise Http404


class RefundRequestApproveAPIView(RefundRequestActionBase):
    def post(self, request, pk):
        req = RefundService.approve_and_process(self.get_refund(pk), request.user, request.data.get("review_notes", ""))
        AuditService.log(request, "refund_approved_processed", "RefundRequest", req.pk, detail={"amount": str(req.amount)})
        return Response(RefundRequestSerializer(req, context={"request": request}).data)


class RefundRequestRejectAPIView(RefundRequestActionBase):
    def post(self, request, pk):
        req = RefundService.reject(self.get_refund(pk), request.user, request.data.get("review_notes", ""))
        AuditService.log(request, "refund_rejected", "RefundRequest", req.pk)
        return Response(RefundRequestSerializer(req, context={"request": request}).data)


class PatientBillingSummaryAPIView(BillingBase):
    def get(self, request, patient_id):
        qs = Patient.objects.all()
        if request.user.role == Role.PATIENT:
            qs = qs.filter(user=request.user)
        try:
            patient = qs.get(pk=patient_id)
        except Patient.DoesNotExist:
            raise Http404

        invoices = Invoice.objects.filter(patient=patient).select_related("doctor__user", "department", "admission", "appointment").order_by("-id")[:50]
        payments = Payment.objects.filter(patient=patient).select_related("invoice").order_by("-paid_at")[:50]
        claims = InsuranceClaim.objects.filter(patient=patient).select_related("insurance_company", "invoice").order_by("-created_at")[:30]
        refunds = RefundRequest.objects.filter(patient=patient).select_related("invoice").order_by("-created_at")[:30]
        admissions = Admission.objects.filter(patient=patient).exclude(status="discharged").select_related("bed__ward", "attending_doctor__user")[:5]
        appointments = Appointment.objects.filter(patient=patient).exclude(status="cancelled").select_related("doctor__user", "department").order_by("-appointment_date")[:10]

        active_invs = Invoice.objects.filter(patient=patient).exclude(status="cancelled")
        total_billed = active_invs.aggregate(s=Sum("total_amount"))["s"] or ZERO
        total_paid = active_invs.aggregate(s=Sum("amount_paid"))["s"] or ZERO
        total_due = active_invs.aggregate(s=Sum("balance_due"))["s"] or ZERO

        return Response({
            "patient": {
                "id": patient.pk,
                "patient_id": patient.patient_id,
                "full_name": patient.full_name,
                "phone": patient.phone,
                "gender": patient.gender,
                "age": patient.age,
            },
            "totals": {
                "total_billed": str(total_billed),
                "total_paid": str(total_paid),
                "total_outstanding": str(total_due),
                "advance_balance": str(BillingService.advance_balance(patient)),
            },
            "active_admissions": [
                {
                    "id": a.pk,
                    "admission_no": a.admission_no,
                    "bed": str(a.bed) if a.bed else "Unassigned",
                    "doctor": str(a.attending_doctor),
                    "admitted_at": a.admitted_at,
                }
                for a in admissions
            ],
            "recent_appointments": [
                {
                    "id": ap.pk,
                    "date": ap.appointment_date,
                    "doctor": str(ap.doctor),
                    "department": ap.department.name,
                    "status": ap.status,
                }
                for ap in appointments
            ],
            "invoices": [
                {
                    "id": inv.pk,
                    "invoice_number": inv.invoice_number,
                    "invoice_type": inv.invoice_type,
                    "invoice_type_label": inv.get_invoice_type_display(),
                    "invoice_date": inv.invoice_date,
                    "status": inv.status,
                    "total_amount": str(inv.total_amount),
                    "amount_paid": str(inv.amount_paid),
                    "balance_due": str(inv.balance_due),
                }
                for inv in invoices
            ],
            "payments": [
                {
                    "id": p.pk,
                    "receipt_number": p.receipt_number,
                    "payment_type": p.payment_type,
                    "method": p.get_method_display(),
                    "amount": str(p.amount),
                    "verification_status": p.verification_status,
                    "invoice_number": p.invoice.invoice_number if p.invoice else "Advance",
                    "paid_at": p.paid_at,
                }
                for p in payments
            ],
            "insurance_claims": InsuranceClaimSerializer(claims, many=True, context={"request": request}).data,
            "refund_requests": RefundRequestSerializer(refunds, many=True, context={"request": request}).data,
        })


class BillingDashboardAPIView(BillingBase):
    """Real-time, permission-aware billing analytics with date filters, distinguishing billed vs collected."""

    def get(self, request):
        today = timezone.localdate()
        month_start = today.replace(day=1)
        year_start = today.replace(month=1, day=1)

        from_str = request.query_params.get("from")
        to_str = request.query_params.get("to")
        try:
            start_date = timezone.datetime.fromisoformat(from_str).date() if from_str else month_start
            end_date = timezone.datetime.fromisoformat(to_str).date() if to_str else today
        except ValueError:
            raise serializers.ValidationError({"detail": "Invalid date format. Use YYYY-MM-DD."})

        active_invoices = Invoice.objects.exclude(status="cancelled")
        verified_payments = Payment.objects.filter(verification_status="verified")

        if request.user.role == Role.PATIENT:
            active_invoices = active_invoices.filter(patient__user=request.user)
            verified_payments = verified_payments.filter(patient__user=request.user)

        # Today, Month, Year collections (verified payments minus verified refunds)
        def net_collections(qs):
            pay = qs.filter(payment_type="payment").aggregate(s=Sum("amount"))["s"] or ZERO
            ref = qs.filter(payment_type="refund").aggregate(s=Sum("amount"))["s"] or ZERO
            return pay - ref

        today_coll = net_collections(verified_payments.filter(paid_at__date=today))
        month_coll = net_collections(verified_payments.filter(paid_at__date__gte=month_start))
        year_coll = net_collections(verified_payments.filter(paid_at__date__gte=year_start))

        # Filtered range totals
        range_invoices = active_invoices.filter(invoice_date__gte=start_date, invoice_date__lte=end_date)
        range_payments = verified_payments.filter(paid_at__date__gte=start_date, paid_at__date__lte=end_date)
        range_billed = range_invoices.aggregate(s=Sum("total_amount"))["s"] or ZERO
        range_received = range_payments.filter(payment_type="payment").aggregate(s=Sum("amount"))["s"] or ZERO
        range_refunds = range_payments.filter(payment_type="refund").aggregate(s=Sum("amount"))["s"] or ZERO

        today_billing = active_invoices.filter(invoice_date=today).aggregate(s=Sum("total_amount"))["s"] or ZERO
        total_outstanding = active_invoices.aggregate(s=Sum("balance_due"))["s"] or ZERO
        pending_count = active_invoices.filter(status__in=["issued", "partially_paid", "overdue"]).count()

        opd_rev = active_invoices.filter(invoice_type__in=["opd", "doctor_consultation"]).aggregate(s=Sum("amount_paid"))["s"] or ZERO
        ipd_rev = active_invoices.filter(invoice_type__in=["ipd", "icu", "bed", "nursing", "discharge"]).aggregate(s=Sum("amount_paid"))["s"] or ZERO
        pharmacy_rev = active_invoices.filter(invoice_type="pharmacy").aggregate(s=Sum("amount_paid"))["s"] or ZERO
        lab_rev = active_invoices.filter(invoice_type__in=["laboratory", "radiology"]).aggregate(s=Sum("amount_paid"))["s"] or ZERO

        # Trend for last 7 days ending at end_date
        trend = []
        for i in range(6, -1, -1):
            day = end_date - timedelta(days=i)
            day_inv = active_invoices.filter(invoice_date=day).aggregate(s=Sum("total_amount"))["s"] or ZERO
            day_p = verified_payments.filter(payment_type="payment", paid_at__date=day).aggregate(s=Sum("amount"))["s"] or ZERO
            trend.append({"date": day.strftime("%d-%b"), "billing": float(day_inv), "collection": float(day_p)})

        status_counts = active_invoices.values("status").annotate(count=Count("id"))
        status_dist = {item["status"]: item["count"] for item in status_counts}

        method_rows = (
            range_payments.filter(payment_type="payment")
            .values("method")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("-total")
        )
        payment_methods = [
            {"method": r["method"], "label": dict(Payment._meta.get_field("method").choices).get(r["method"], r["method"]), "total": float(r["total"] or 0), "count": r["count"]}
            for r in method_rows
        ]

        claims_qs = InsuranceClaim.objects.all()
        if request.user.role == Role.PATIENT:
            claims_qs = claims_qs.filter(patient__user=request.user)
        claims_summary = {
            "total": claims_qs.count(),
            "pending": claims_qs.filter(status__in=["draft", "submitted", "under_review"]).count(),
            "approved_amount": str(claims_qs.filter(status__in=["approved", "partially_approved", "settled"]).aggregate(s=Sum("approved_amount"))["s"] or ZERO),
            "settled_amount": str(claims_qs.filter(status="settled").aggregate(s=Sum("settled_amount"))["s"] or ZERO),
        }

        recent_txns = verified_payments.select_related("patient", "invoice").order_by("-paid_at")[:10]
        recent_data = [
            {
                "id": p.id,
                "receipt_number": p.receipt_number,
                "patient_name": p.patient.full_name,
                "patient_id": p.patient.patient_id,
                "invoice_number": p.invoice.invoice_number if p.invoice else "Advance",
                "payment_type": p.payment_type,
                "method": p.get_method_display(),
                "amount": str(p.amount),
                "reference": p.reference,
                "paid_at": p.paid_at.strftime("%d-%b-%Y %H:%M"),
            }
            for p in recent_txns
        ]

        pending_invoices = active_invoices.filter(balance_due__gt=0).select_related("patient").order_by("-balance_due")[:10]
        pending_data = [
            {
                "id": inv.id,
                "invoice_number": inv.invoice_number,
                "patient_name": inv.patient.full_name,
                "patient_id": inv.patient.patient_id,
                "invoice_type": inv.get_invoice_type_display(),
                "total_amount": str(inv.total_amount),
                "amount_paid": str(inv.amount_paid),
                "balance_due": str(inv.balance_due),
                "status": inv.status,
                "created_at": inv.created_at.strftime("%d-%b-%Y"),
            }
            for inv in pending_invoices
        ]

        recent_invoices = active_invoices.select_related("patient").order_by("-id")[:10]
        recent_inv_data = [
            {
                "id": inv.id,
                "invoice_number": inv.invoice_number,
                "patient_name": inv.patient.full_name,
                "patient_id": inv.patient.patient_id,
                "invoice_type": inv.get_invoice_type_display(),
                "total_amount": str(inv.total_amount),
                "amount_paid": str(inv.amount_paid),
                "balance_due": str(inv.balance_due),
                "status": inv.status,
                "invoice_date": inv.invoice_date.strftime("%d-%b-%Y"),
            }
            for inv in recent_invoices
        ]

        return Response({
            "range": {"from": start_date.isoformat(), "to": end_date.isoformat()},
            "cards": [
                {"key": "today_collection", "label": "Today's Collections", "value": f"₹{today_coll:,.2f}", "tone": "success"},
                {"key": "monthly_revenue", "label": "Monthly Collections", "value": f"₹{month_coll:,.2f}", "tone": "info"},
                {"key": "yearly_collection", "label": "Yearly Collections", "value": f"₹{year_coll:,.2f}", "tone": "primary"},
                {"key": "total_billed", "label": "Billed (Selected Range)", "value": f"₹{range_billed:,.2f}", "tone": "neutral"},
                {"key": "total_outstanding", "label": "Total Outstanding", "value": f"₹{total_outstanding:,.2f}", "tone": "danger" if total_outstanding > 0 else "success"},
                {"key": "refunds_range", "label": "Refunds (Selected Range)", "value": f"₹{range_refunds:,.2f}", "tone": "warning" if range_refunds > 0 else "neutral"},
            ],
            "metrics": {
                "today_billing": str(today_billing),
                "today_collection": str(today_coll),
                "monthly_collection": str(month_coll),
                "yearly_collection": str(year_coll),
                "range_billed": str(range_billed),
                "range_received": str(range_received),
                "range_refunds": str(range_refunds),
                "total_outstanding": str(total_outstanding),
                "pending_invoices_count": pending_count,
                "paid_invoices_count": status_dist.get("paid", 0),
                "partially_paid_count": status_dist.get("partially_paid", 0),
                "pending_refund_requests": RefundRequest.objects.filter(status="requested").count() if request.user.role != Role.PATIENT else 0,
            },
            "claims_summary": claims_summary,
            "payment_methods": payment_methods,
            "category_revenue": [
                {"category": "OPD Consultations", "revenue": float(opd_rev)},
                {"category": "IPD & Admissions", "revenue": float(ipd_rev)},
                {"category": "Pharmacy Supplies", "revenue": float(pharmacy_rev)},
                {"category": "Diagnostics (Lab/Radio)", "revenue": float(lab_rev)},
            ],
            "trend": trend,
            "status_dist": status_dist,
            "recent_transactions": recent_data,
            "pending_invoices": pending_data,
            "recent_invoices": recent_inv_data,
        })


class BillingReportsAPIView(BillingBase):
    read_roles = Role.ADMINS + Role.FINANCE

    def get(self, request):
        today = timezone.localdate()
        report_type = request.query_params.get("type", "collections")
        from_str = request.query_params.get("from") or today.replace(day=1).isoformat()
        to_str = request.query_params.get("to") or today.isoformat()
        try:
            start = timezone.datetime.fromisoformat(from_str).date()
            end = timezone.datetime.fromisoformat(to_str).date()
        except ValueError:
            raise serializers.ValidationError({"detail": "Invalid date format. Use YYYY-MM-DD."})

        invs = Invoice.objects.exclude(status="cancelled").filter(invoice_date__gte=start, invoice_date__lte=end).select_related("patient", "doctor__user", "department")
        pays = Payment.objects.filter(verification_status="verified", paid_at__date__gte=start, paid_at__date__lte=end).select_related("patient", "invoice")

        if report_type == "collections":
            rows = [
                {
                    "receipt_number": p.receipt_number,
                    "date": p.paid_at.strftime("%Y-%m-%d %H:%M"),
                    "patient_id": p.patient.patient_id,
                    "patient": p.patient.full_name,
                    "invoice": p.invoice.invoice_number if p.invoice else "Advance",
                    "type": p.payment_type,
                    "method": p.get_method_display(),
                    "reference": p.reference or "—",
                    "amount": str(p.amount),
                }
                for p in pays.filter(payment_type__in=["payment", "advance"]).order_by("-paid_at")[:500]
            ]
            total = pays.filter(payment_type__in=["payment", "advance"]).aggregate(s=Sum("amount"))["s"] or ZERO
            summary = {"total_collected": f"₹{total:,.2f}", "transactions": len(rows)}
        elif report_type == "invoices":
            rows = [
                {
                    "invoice_number": i.invoice_number,
                    "date": i.invoice_date.isoformat(),
                    "patient_id": i.patient.patient_id,
                    "patient": i.patient.full_name,
                    "type": i.get_invoice_type_display(),
                    "status": i.status,
                    "subtotal": str(i.subtotal),
                    "tax": str(i.total_tax),
                    "total_amount": str(i.total_amount),
                    "amount_paid": str(i.amount_paid),
                    "balance_due": str(i.balance_due),
                }
                for i in invs[:500]
            ]
            summary = {
                "invoice_count": invs.count(),
                "total_billed": f"₹{(invs.aggregate(s=Sum('total_amount'))['s'] or ZERO):,.2f}",
                "total_paid": f"₹{(invs.aggregate(s=Sum('amount_paid'))['s'] or ZERO):,.2f}",
            }
        elif report_type == "outstanding":
            out_qs = Invoice.objects.exclude(status="cancelled").filter(balance_due__gt=0).select_related("patient").order_by("-balance_due")
            rows = [
                {
                    "invoice_number": i.invoice_number,
                    "invoice_date": i.invoice_date.isoformat(),
                    "due_date": i.due_date.isoformat(),
                    "patient_id": i.patient.patient_id,
                    "patient": i.patient.full_name,
                    "status": i.status,
                    "total_amount": str(i.total_amount),
                    "amount_paid": str(i.amount_paid),
                    "balance_due": str(i.balance_due),
                }
                for i in out_qs[:500]
            ]
            summary = {"open_invoices": out_qs.count(), "total_outstanding": f"₹{(out_qs.aggregate(s=Sum('balance_due'))['s'] or ZERO):,.2f}"}
        elif report_type == "refunds":
            ref_qs = pays.filter(payment_type="refund").order_by("-paid_at")
            rows = [
                {
                    "receipt_number": p.receipt_number,
                    "date": p.paid_at.strftime("%Y-%m-%d %H:%M"),
                    "patient_id": p.patient.patient_id,
                    "patient": p.patient.full_name,
                    "invoice": p.invoice.invoice_number if p.invoice else "Advance",
                    "method": p.get_method_display(),
                    "amount": str(p.amount),
                    "notes": p.notes,
                }
                for p in ref_qs[:500]
            ]
            summary = {"refund_count": ref_qs.count(), "total_refunded": f"₹{(ref_qs.aggregate(s=Sum('amount'))['s'] or ZERO):,.2f}"}
        elif report_type == "opd_ipd":
            grouped = invs.values("invoice_type").annotate(count=Count("id"), billed=Sum("total_amount"), paid=Sum("amount_paid"), due=Sum("balance_due")).order_by("-billed")
            rows = [
                {
                    "invoice_type": g["invoice_type"],
                    "invoices": g["count"],
                    "total_billed": str(g["billed"] or ZERO),
                    "amount_paid": str(g["paid"] or ZERO),
                    "balance_due": str(g["due"] or ZERO),
                }
                for g in grouped
            ]
            summary = {"categories": len(rows)}
        elif report_type == "doctor_department":
            grouped = invs.values("department__name", "doctor__user__first_name", "doctor__user__last_name").annotate(
                count=Count("id"), billed=Sum("total_amount"), paid=Sum("amount_paid")
            ).order_by("-billed")
            rows = [
                {
                    "department": g["department__name"] or "Unassigned",
                    "doctor": f"Dr. {g['doctor__user__first_name'] or ''} {g['doctor__user__last_name'] or ''}".strip() if g["doctor__user__first_name"] else "Hospital / Unassigned",
                    "invoices": g["count"],
                    "total_billed": str(g["billed"] or ZERO),
                    "collected": str(g["paid"] or ZERO),
                }
                for g in grouped
            ]
            summary = {"groups": len(rows)}
        elif report_type == "payment_methods":
            grouped = pays.filter(payment_type__in=["payment", "advance"]).values("method").annotate(count=Count("id"), total=Sum("amount")).order_by("-total")
            rows = [{"method": g["method"], "transactions": g["count"], "total_collected": str(g["total"] or ZERO)} for g in grouped]
            summary = {"methods_used": len(rows)}
        elif report_type == "insurance_claims":
            clms = InsuranceClaim.objects.filter(created_at__date__gte=start, created_at__date__lte=end).select_related("patient", "invoice", "insurance_company")
            rows = [
                {
                    "claim_number": c.claim_number,
                    "patient": c.patient.full_name,
                    "invoice": c.invoice.invoice_number,
                    "company": c.insurance_company.name,
                    "policy_number": c.policy_number,
                    "status": c.status,
                    "claim_amount": str(c.claim_amount),
                    "approved_amount": str(c.approved_amount),
                    "settled_amount": str(c.settled_amount),
                }
                for c in clms[:500]
            ]
            summary = {"claims_count": clms.count()}
        else:
            raise serializers.ValidationError({"type": "Unknown billing report type."})

        AuditService.log(request, "billing_report_view", "BillingReport", report_type)
        return Response({"type": report_type, "range": {"from": start.isoformat(), "to": end.isoformat()}, "summary": summary, "rows": rows})
