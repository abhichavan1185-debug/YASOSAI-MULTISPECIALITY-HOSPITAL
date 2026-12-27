from decimal import Decimal

from django.core.management import call_command

from accounts.roles import Role
from admissions.models import Admission
from billing.models import InsuranceCompany, Invoice, Payment, ServiceCharge, TaxConfiguration
from wards.models import Bed, BedMaintenanceLog, Ward
from wards.services import WardSetupService

from .base import HospitalTestCase


class Wards60BedsTests(HospitalTestCase):
    def test_60_bed_setup_is_exact_and_idempotent(self):
        # Clear base beds/wards created in HospitalTestCase.setUpClass to test clean initial 60-bed setup
        Bed.objects.all().delete()
        Ward.objects.all().delete()

        res1 = WardSetupService.ensure_60_beds()
        self.assertEqual(res1["standard_beds_total"], 60)
        self.assertEqual(Bed.objects.count(), 60)
        self.assertEqual(Ward.objects.count(), 5)
        self.assertEqual(Ward.objects.get(code="GEN").beds.count(), 20)
        self.assertEqual(Ward.objects.get(code="SEMI").beds.count(), 15)
        self.assertEqual(Ward.objects.get(code="PVT").beds.count(), 10)
        self.assertEqual(Ward.objects.get(code="ICU").beds.count(), 10)
        self.assertEqual(Ward.objects.get(code="EMER").beds.count(), 5)

        # Running setup again (both via service and management command) creates zero duplicates
        res2 = WardSetupService.ensure_60_beds()
        self.assertEqual((res2["created_wards"], res2["created_beds"]), (0, 0))
        call_command("setup_wards_60_beds")
        self.assertEqual(Bed.objects.count(), 60)

    def test_setup_60_beds_endpoint_permissions(self):
        self.assertEqual(self.as_role(Role.NURSE).post("/api/wards/setup-60-beds/").status_code, 403)
        self.assertEqual(self.as_role(Role.PATIENT).post("/api/wards/setup-60-beds/").status_code, 403)
        r = self.as_role(Role.HOSPITAL_ADMIN).post("/api/wards/setup-60-beds/")
        self.assertEqual(r.status_code, 200)

    def test_bed_cleaning_maintenance_reservation_and_reports(self):
        nurse = self.as_role(Role.NURSE)
        rec = self.as_role(Role.RECEPTIONIST)

        # Reserve and release
        self.assertEqual(rec.post(f"/api/wards/beds/{self.bed1.pk}/reserve/").status_code, 200)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "reserved")
        self.assertEqual(rec.post(f"/api/wards/beds/{self.bed1.pk}/release-reservation/").status_code, 200)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "available")

        # Mark maintenance & complete maintenance
        m = nurse.post(f"/api/wards/beds/{self.bed1.pk}/mark-maintenance/", {"reason": "Oxygen valve check"})
        self.assertEqual(m.status_code, 200)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "maintenance")

        # Cannot admit to maintenance bed
        bad_adm = rec.post("/api/admissions/admissions/", {
            "patient": self.patient.pk, "attending_doctor": self.doctor.pk, "department": self.dept.pk, "bed": self.bed1.pk
        })
        self.assertEqual(bad_adm.status_code, 400)

        # Complete maintenance -> available
        cm = nurse.post(f"/api/wards/beds/{self.bed1.pk}/complete-maintenance/", {"resolution_notes": "Replaced valve"})
        self.assertEqual(cm.status_code, 200)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "available")
        self.assertEqual(BedMaintenanceLog.objects.filter(bed=self.bed1, status="completed").count(), 1)

        # Admit to bed1 -> transfer to bed2 -> bed1 goes to cleaning -> complete cleaning -> available
        adm = rec.post("/api/admissions/admissions/", {
            "patient": self.patient.pk, "attending_doctor": self.doctor.pk, "department": self.dept.pk, "bed": self.bed1.pk
        })
        self.assertEqual(adm.status_code, 201)
        # Cannot place occupied bed under maintenance
        self.assertEqual(nurse.post(f"/api/wards/beds/{self.bed1.pk}/mark-maintenance/", {"reason": "x"}).status_code, 400)

        tr = nurse.post(f"/api/admissions/admissions/{adm.data['id']}/transfer/", {"bed": self.bed2.pk, "reason": "Upgrade"})
        self.assertEqual(tr.status_code, 200)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "cleaning")
        self.assertEqual(nurse.post(f"/api/wards/beds/{self.bed1.pk}/complete-cleaning/").status_code, 200)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "available")

        # Overview & Ward Reports
        ov = nurse.get("/api/wards/overview/")
        self.assertEqual(ov.status_code, 200)
        self.assertEqual(ov.data["summary"]["occupied"], 1)
        rep = nurse.get("/api/wards/reports/")
        self.assertEqual(rep.status_code, 200)
        self.assertIn("ward_breakdown", rep.data)
        self.assertEqual(self.as_role(Role.PATIENT).get("/api/wards/overview/").status_code, 403)

    def test_ipd_billing_preserves_transfer_segments_without_duplication(self):
        rec = self.as_role(Role.RECEPTIONIST)
        bil = self.as_role(Role.BILLING_EXECUTIVE)
        adm = rec.post("/api/admissions/admissions/", {
            "patient": self.patient.pk, "attending_doctor": self.doctor.pk, "department": self.dept.pk, "bed": self.bed1.pk
        }).data
        rec.post(f"/api/admissions/admissions/{adm['id']}/transfer/", {"bed": self.bed2.pk, "reason": "Step up"})
        inv_r1 = bil.post("/api/billing/invoices/generate-ipd/", {"admission": adm["id"]})
        self.assertEqual(inv_r1.status_code, 200)
        room_items_1 = [i for i in inv_r1.data["items"] if i["category"] == "room"]
        self.assertEqual(len(room_items_1), 2)
        # Re-generating IPD bill does not duplicate room line items
        inv_r2 = bil.post("/api/billing/invoices/generate-ipd/", {"admission": adm["id"]})
        room_items_2 = [i for i in inv_r2.data["items"] if i["category"] == "room"]
        self.assertEqual(len(room_items_2), 2)


class BillingEnterpriseTests(HospitalTestCase):
    def test_catalogue_item_idempotency_verification_insurance_refunds_and_reports(self):
        bil = self.as_role(Role.BILLING_EXECUTIVE)
        rec = self.as_role(Role.RECEPTIONIST)
        pat = self.as_role(Role.PATIENT)

        tc = TaxConfiguration.objects.create(name="Equip 12%", hsn_sac_code="9018", rate=Decimal("12.00"), tax_type="taxable")
        sc = ServiceCharge.objects.create(code="PROC-1", name="Cardiac Echo", category="procedure", price=Decimal("1000.00"), tax_configuration=tc)

        inv = bil.post("/api/billing/invoices/", {"patient": self.patient.pk, "invoice_type": "opd"}).data
        r_add = bil.post(f"/api/billing/invoices/{inv['id']}/add-catalogue-item/", {"service_charge": sc.pk, "quantity": 1})
        self.assertEqual(r_add.status_code, 200)
        self.assertEqual(Decimal(r_add.data["total_amount"]), Decimal("1120.00"))

        # Pending verification payment should NOT reduce balance_due until verified
        p_pend = bil.post("/api/billing/payments/", {
            "patient": self.patient.pk,
            "invoice": inv["id"],
            "method": "upi",
            "amount": "320.00",
            "reference": "UTR-PEND-1",
            "verification_status": "pending_verification",
            "idempotency_key": "IDEM-KEY-1",
        })
        self.assertEqual(p_pend.status_code, 201, p_pend.data)
        self.assertEqual(Invoice.objects.get(pk=inv["id"]).balance_due, Decimal("1120.00"))

        # Duplicate idempotency key is rejected
        dup = bil.post("/api/billing/payments/", {
            "patient": self.patient.pk,
            "invoice": inv["id"],
            "method": "upi",
            "amount": "320.00",
            "reference": "UTR-PEND-2",
            "idempotency_key": "IDEM-KEY-1",
        })
        self.assertEqual(dup.status_code, 400)

        # Patient cannot verify payment; Billing Executive can verify
        self.assertEqual(pat.post(f"/api/billing/payments/{p_pend.data['id']}/verify/", {"verification_status": "verified"}).status_code, 403)
        self.assertEqual(bil.post(f"/api/billing/payments/{p_pend.data['id']}/verify/", {"verification_status": "verified"}).status_code, 200)
        self.assertEqual(Invoice.objects.get(pk=inv["id"]).balance_due, Decimal("800.00"))

        # Insurance Claim lifecycle: create -> submit -> approve -> settle
        co = InsuranceCompany.objects.create(name="Star Health Demo", code="STAR", payer_type="insurance")
        clm = rec.post("/api/billing/insurance-claims/", {
            "patient": self.patient.pk,
            "invoice": inv["id"],
            "insurance_company": co.pk,
            "policy_number": "POL-9988",
            "claim_amount": "800.00",
        })
        self.assertEqual(clm.status_code, 201, clm.data)
        cid = clm.data["id"]
        self.assertEqual(rec.post(f"/api/billing/insurance-claims/{cid}/submit/").status_code, 200)
        self.assertEqual(rec.post(f"/api/billing/insurance-claims/{cid}/approve/", {"approved_amount": "500.00"}).status_code, 403)
        self.assertEqual(bil.post(f"/api/billing/insurance-claims/{cid}/approve/", {"approved_amount": "500.00"}).status_code, 200)
        self.assertEqual(bil.post(f"/api/billing/insurance-claims/{cid}/settle/", {"settled_amount": "500.00", "reference": "CLM-UTR"}).status_code, 200)

        inv_obj = Invoice.objects.get(pk=inv["id"])
        self.assertEqual((inv_obj.amount_paid, inv_obj.balance_due, inv_obj.status), (Decimal("820.00"), Decimal("300.00"), "partially_paid"))

        # Refund Request workflow -> approve & process -> duplicate approval blocked
        rreq = rec.post("/api/billing/refund-requests/", {
            "patient": self.patient.pk,
            "invoice": inv["id"],
            "amount": "100.00",
            "method": "bank_transfer",
            "reason": "Overcharge adjustment",
        })
        self.assertEqual(rreq.status_code, 201, rreq.data)
        rid = rreq.data["id"]
        self.assertEqual(rec.post(f"/api/billing/refund-requests/{rid}/approve/").status_code, 403)
        self.assertEqual(bil.post(f"/api/billing/refund-requests/{rid}/approve/").status_code, 200)
        self.assertEqual(bil.post(f"/api/billing/refund-requests/{rid}/approve/").status_code, 400)
        inv_obj.refresh_from_db()
        self.assertEqual(inv_obj.amount_paid, Decimal("720.00"))

        # Dashboard, Patient Summary, and Billing Reports
        self.assertEqual(bil.get("/api/billing/dashboard/").status_code, 200)
        self.assertEqual(pat.get(f"/api/billing/patient-summary/{self.patient.pk}/").status_code, 200)
        self.assertEqual(pat.get(f"/api/billing/patient-summary/{self.other_patient.pk}/").status_code, 404)
        for rtype in ("collections", "invoices", "outstanding", "refunds", "opd_ipd", "doctor_department", "payment_methods", "insurance_claims"):
            resp = bil.get(f"/api/billing/reports/?type={rtype}")
            self.assertEqual(resp.status_code, 200, f"{rtype}: {resp.data}")
        self.assertEqual(rec.get("/api/billing/reports/?type=collections").status_code, 403)
