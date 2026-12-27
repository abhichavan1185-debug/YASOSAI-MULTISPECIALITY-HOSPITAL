from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from accounts.roles import Role
from admissions.models import Admission
from appointments.models import Appointment
from billing.models import Invoice
from inventory.models import InventoryItem, PurchaseOrder, PurchaseOrderItem, Supplier
from laboratory.models import LabTest, LabTestParameter
from operation_theatre.models import OTRoom
from pharmacy.models import Medicine, MedicineBatch
from patients.models import Allergy
from wards.models import Bed

from .base import HospitalTestCase


class AppointmentTests(HospitalTestCase):
    def slot(self, client, day):
        r = client.get(f"/api/appointments/slots/?doctor={self.doctor.pk}&date={day}")
        self.assertEqual(r.status_code, 200)
        free = [s for s in r.data["slots"] if s["available"]]
        self.assertTrue(free)
        return free[0]

    def book(self, client, day, slot, patient=None):
        return client.post("/api/appointments/appointments/", {"patient": (patient or self.patient).pk, "doctor": self.doctor.pk, "department": self.dept.pk,
                                                                "appointment_date": str(day), "start_time": slot["start_time"], "end_time": slot["end_time"], "reason": "checkup"})

    def test_double_booking_prevented_and_cancel_frees_slot(self):
        day = self.future_day()
        rec = self.as_role(Role.RECEPTIONIST)
        slot = self.slot(rec, day)
        first = self.book(rec, day, slot)
        self.assertEqual(first.status_code, 201, first.data)
        second = self.book(rec, day, slot, self.other_patient)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(rec.post(f"/api/appointments/appointments/{first.data['id']}/cancel/", {"reason": "test"}).status_code, 200)
        self.assertEqual(self.book(rec, day, slot, self.other_patient).status_code, 201)

    def test_booking_outside_schedule_and_past_rejected(self):
        rec = self.as_role(Role.RECEPTIONIST)
        bad = {"start_time": "20:00:00", "end_time": "20:15:00"}
        self.assertEqual(self.book(rec, self.future_day(), bad).status_code, 400)
        past = {"start_time": "09:00:00", "end_time": "09:15:00"}
        self.assertEqual(self.book(rec, self.future_day(-1), past).status_code, 400)

    def test_department_must_match_doctor(self):
        from departments.models import Department
        other = Department.objects.create(code="X", name="Other")
        rec = self.as_role(Role.RECEPTIONIST)
        slot = self.slot(rec, self.future_day())
        r = rec.post("/api/appointments/appointments/", {"patient": self.patient.pk, "doctor": self.doctor.pk, "department": other.pk, "appointment_date": str(self.future_day()),
                                                          "start_time": slot["start_time"], "end_time": slot["end_time"]})
        self.assertEqual(r.status_code, 400)

    def test_patient_books_for_self_only_and_reschedule(self):
        day = self.future_day()
        pc = self.as_role(Role.PATIENT)
        slot = self.slot(pc, day)
        r = self.book(pc, day, slot, patient=self.other_patient)  # attempt to book for someone else
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["patient"], self.patient.pk)
        slots = [s for s in pc.get(f"/api/appointments/slots/?doctor={self.doctor.pk}&date={day}").data["slots"] if s["available"]]
        rs = pc.post(f"/api/appointments/appointments/{r.data['id']}/reschedule/", {"appointment_date": str(day), "start_time": slots[0]["start_time"], "end_time": slots[0]["end_time"]})
        self.assertEqual(rs.status_code, 201, rs.data)
        self.assertEqual(Appointment.objects.get(pk=r.data["id"]).status, "rescheduled")

    def test_check_in_generates_incrementing_tokens(self):
        today = timezone.localdate()
        rec = self.as_role(Role.RECEPTIONIST)
        tokens = []
        for p in (self.patient, self.other_patient):
            a = Appointment.objects.create(patient=p, doctor=self.doctor, department=self.dept, appointment_date=today,
                                           start_time=f"09:{len(tokens) * 15:02d}:00", end_time=f"09:{len(tokens) * 15 + 15:02d}:00")
            r = rec.post(f"/api/appointments/appointments/{a.pk}/check-in/")
            self.assertEqual(r.status_code, 201, r.data)
            tokens.append(r.data["token_number"])
        self.assertEqual(tokens, [1, 2])


class AdmissionDischargeBillingTests(HospitalTestCase):
    def admit(self, bed):
        return self.as_role(Role.RECEPTIONIST).post("/api/admissions/admissions/", {"patient": self.patient.pk, "attending_doctor": self.doctor.pk, "department": self.dept.pk, "bed": bed.pk, "provisional_diagnosis": "Fever"})

    def test_bed_occupancy_and_conflicts(self):
        r = self.admit(self.bed1)
        self.assertEqual(r.status_code, 201, r.data)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "occupied")
        again = self.as_role(Role.RECEPTIONIST).post("/api/admissions/admissions/", {"patient": self.other_patient.pk, "attending_doctor": self.doctor.pk, "department": self.dept.pk, "bed": self.bed1.pk})
        self.assertEqual(again.status_code, 400)
        dup_patient = self.admit(self.bed2)
        self.assertEqual(dup_patient.status_code, 409)  # one open admission per patient

    def test_status_cannot_be_forced_via_crud(self):
        adm = self.admit(self.bed1).data
        self.as_role(Role.DOCTOR).patch(f"/api/admissions/admissions/{adm['id']}/", {"status": "discharged"})
        self.assertEqual(Admission.objects.get(pk=adm["id"]).status, "admitted")

    def test_transfer_releases_old_bed(self):
        adm = self.admit(self.bed1).data
        r = self.as_role(Role.NURSE).post(f"/api/admissions/admissions/{adm['id']}/transfer/", {"bed": self.bed2.pk, "reason": "step down"})
        self.assertEqual(r.status_code, 200, r.data)
        self.bed1.refresh_from_db(); self.bed2.refresh_from_db()
        self.assertEqual((self.bed1.status, self.bed2.status), ("cleaning", "occupied"))
        hist = self.as_role(Role.NURSE).get(f"/api/admissions/bed-history/?admission={adm['id']}")
        self.assertEqual(len(self.results(hist)), 2)

    def test_full_discharge_workflow_requires_billing_clearance(self):
        adm = self.admit(self.bed1).data
        doc, bil = self.as_role(Role.DOCTOR), self.as_role(Role.BILLING_EXECUTIVE)
        req = doc.post("/api/discharge/discharge-requests/initiate/", {"admission": adm["id"]})
        self.assertEqual(req.status_code, 201)
        rid = req.data["id"]
        self.assertEqual(doc.post(f"/api/discharge/discharge-requests/{rid}/approve/").status_code, 400)  # no summary yet
        s = doc.post("/api/discharge/discharge-summaries/", {"request": rid, "final_diagnosis": "Viral fever", "treatment_summary": "Supportive care", "condition_at_discharge": "recovered"})
        self.assertEqual(s.status_code, 201, s.data)
        self.assertEqual(doc.post(f"/api/discharge/discharge-requests/{rid}/approve/").status_code, 200)
        self.assertEqual(doc.post(f"/api/discharge/discharge-requests/{rid}/complete/").status_code, 400)  # billing not cleared
        clear = bil.post(f"/api/discharge/discharge-requests/{rid}/clear-billing/")
        self.assertEqual(clear.status_code, 400)  # room charges outstanding
        inv = Invoice.objects.get(admission_id=adm["id"])
        self.assertGreater(inv.balance_due, 0)
        pay = bil.post("/api/billing/payments/", {"patient": self.patient.pk, "invoice": inv.pk, "method": "upi", "amount": str(inv.balance_due), "reference": "UTR1"})
        self.assertEqual(pay.status_code, 201, pay.data)
        self.assertEqual(bil.post(f"/api/discharge/discharge-requests/{rid}/clear-billing/").status_code, 200)
        self.assertEqual(doc.post(f"/api/discharge/discharge-requests/{rid}/complete/").status_code, 200)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "cleaning")
        self.assertEqual(Admission.objects.get(pk=adm["id"]).status, "discharged")
        pdf = doc.get(f"/api/discharge/discharge-requests/{rid}/summary-pdf/")
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf["Content-Type"], "application/pdf")

    def test_only_admin_can_waive_balance(self):
        adm = self.admit(self.bed1).data
        doc = self.as_role(Role.DOCTOR)
        rid = doc.post("/api/discharge/discharge-requests/initiate/", {"admission": adm["id"]}).data["id"]
        doc.post("/api/discharge/discharge-summaries/", {"request": rid, "final_diagnosis": "x", "treatment_summary": "y"})
        doc.post(f"/api/discharge/discharge-requests/{rid}/approve/")
        r = self.as_role(Role.BILLING_EXECUTIVE).post(f"/api/discharge/discharge-requests/{rid}/clear-billing/", {"force": True, "reason": "x"})
        self.assertEqual(r.status_code, 400)
        r = self.as_role(Role.HOSPITAL_ADMIN).post(f"/api/discharge/discharge-requests/{rid}/clear-billing/", {"force": True, "reason": "charity case"})
        self.assertEqual(r.status_code, 200, r.data)

    def test_paid_invoice_does_not_block_discharge_finalize_or_bed_release(self):
        from datetime import timedelta
        from django.utils import timezone
        from billing.models import Invoice

        adm_obj = self.admit(self.bed1).data
        adm = Admission.objects.get(pk=adm_obj["id"])
        adm.admitted_at = timezone.now() - timedelta(days=5)
        adm.save(update_fields=["admitted_at"])
        adm.bed_history.update(assigned_at=adm.admitted_at)

        doc = self.as_role(Role.DOCTOR)
        bil = self.as_role(Role.BILLING_EXECUTIVE)
        rec = self.as_role(Role.RECEPTIONIST)

        rid = doc.post("/api/discharge/discharge-requests/initiate/", {"admission": adm.pk}).data["id"]
        doc.post("/api/discharge/discharge-summaries/", {"request": rid, "final_diagnosis": "Recovered", "treatment_summary": "IPD care"})
        doc.post(f"/api/discharge/discharge-requests/{rid}/approve/")

        # Generate and fully pay IPD invoice (also leave an old empty draft invoice to ensure it is ignored)
        Invoice.objects.create(patient=self.patient, invoice_type="ipd", admission=adm, status="draft")
        gen = bil.post("/api/billing/invoices/generate-ipd/", {"admission": adm.pk})
        self.assertEqual(gen.status_code, 200)
        inv = Invoice.objects.get(pk=gen.data["id"])
        if inv.status == "draft":
            bil.post(f"/api/billing/invoices/{inv.pk}/issue/")
            inv.refresh_from_db()
        bil.post("/api/billing/payments/", {"patient": self.patient.pk, "invoice": inv.pk, "method": "upi", "amount": str(inv.balance_due), "reference": "UTR-PAID-FINAL"})
        inv.refresh_from_db()
        self.assertEqual(inv.status, "paid")
        paid_total = inv.total_amount

        # Simulate extra days passing between payment and finalization: paid invoice must NOT inflate
        adm.bed_history.update(assigned_at=adm.admitted_at - timedelta(days=4))
        self.assertEqual(self.as_role(Role.DOCTOR).post(f"/api/discharge/discharge-requests/{rid}/finalize/").status_code, 403)
        fin = bil.post(f"/api/discharge/discharge-requests/{rid}/finalize/")
        self.assertEqual(fin.status_code, 200, fin.data)
        self.assertEqual(fin.data["status"], "completed")

        inv.refresh_from_db()
        self.assertEqual(inv.status, "paid")
        self.assertEqual(inv.total_amount, paid_total)

        adm.refresh_from_db()
        self.bed1.refresh_from_db()
        self.assertEqual(adm.status, "discharged")
        self.assertEqual(self.bed1.status, "cleaning")

        # Cannot release-stale when an active admission is present, works when cleaning/available flow completes
        self.assertEqual(rec.post(f"/api/wards/beds/{self.bed1.pk}/release-stale/").status_code, 400)
        self.assertEqual(rec.post(f"/api/wards/beds/{self.bed1.pk}/complete-cleaning/").status_code, 200)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "available")

        ov = rec.get("/api/wards/overview/").data
        bed_entry = next(b for w in ov["wards"] for b in w["beds"] if b["id"] == self.bed1.pk)
        self.assertEqual(bed_entry["status"], "available")
        self.assertIsNone(bed_entry["admission"])

    def test_invoice_totals_payments_refund_advance(self):
        bil = self.as_role(Role.BILLING_EXECUTIVE)
        inv = bil.post("/api/billing/invoices/", {"patient": self.patient.pk, "invoice_type": "opd", "discount_amount": "50"}).data
        for desc, price in [("Consult", "500"), ("Dressing", "250")]:
            self.assertEqual(bil.post("/api/billing/invoice-items/", {"invoice": inv["id"], "category": "consultation", "description": desc, "quantity": "1", "unit_price": price}).status_code, 201)
        i = Invoice.objects.get(pk=inv["id"])
        self.assertEqual((i.subtotal, i.total_amount, i.balance_due), (Decimal("750"), Decimal("700"), Decimal("700")))
        over = bil.post("/api/billing/payments/", {"patient": self.patient.pk, "invoice": i.pk, "method": "cash", "amount": "800"})
        self.assertEqual(over.status_code, 400)
        self.assertEqual(bil.post("/api/billing/payments/", {"patient": self.patient.pk, "invoice": i.pk, "method": "cash", "amount": "300"}).status_code, 201)
        i.refresh_from_db(); self.assertEqual((i.status, i.balance_due), ("partially_paid", Decimal("400")))
        # advance deposit then apply
        self.assertEqual(bil.post("/api/billing/payments/", {"patient": self.patient.pk, "payment_type": "advance", "method": "card", "amount": "1000"}).status_code, 201)
        self.assertEqual(bil.get(f"/api/billing/advance-balance/{self.patient.pk}/").data["advance_balance"], "1000.00")
        self.assertEqual(bil.post(f"/api/billing/invoices/{i.pk}/apply-advance/", {"amount": "400"}).status_code, 201)
        i.refresh_from_db(); self.assertEqual((i.status, i.balance_due), ("paid", Decimal("0.00")))
        self.assertEqual(bil.get(f"/api/billing/advance-balance/{self.patient.pk}/").data["advance_balance"], "600.00")
        refund = bil.post("/api/billing/payments/", {"patient": self.patient.pk, "invoice": i.pk, "payment_type": "refund", "method": "cash", "amount": "100"})
        self.assertEqual(refund.status_code, 201)
        i.refresh_from_db(); self.assertEqual(i.balance_due, Decimal("100.00"))
        self.assertEqual(bil.post("/api/billing/payments/", {"patient": self.patient.pk, "invoice": i.pk, "payment_type": "refund", "method": "cash", "amount": "5000"}).status_code, 400)
        self.assertEqual(bil.get(f"/api/billing/invoices/{i.pk}/pdf/")["Content-Type"], "application/pdf")

    def test_payments_are_immutable_and_status_not_forgeable(self):
        bil = self.as_role(Role.BILLING_EXECUTIVE)
        inv = bil.post("/api/billing/invoices/", {"patient": self.patient.pk, "invoice_type": "opd", "status": "paid"}).data
        self.assertEqual(Invoice.objects.get(pk=inv["id"]).status, "draft")
        bil.post("/api/billing/invoice-items/", {"invoice": inv["id"], "category": "other", "description": "x", "quantity": "1", "unit_price": "100"})
        p = bil.post("/api/billing/payments/", {"patient": self.patient.pk, "invoice": inv["id"], "method": "cash", "amount": "40"}).data
        self.assertEqual(bil.patch(f"/api/billing/payments/{p['id']}/", {"amount": "1"}).status_code, 400)
        self.assertEqual(bil.delete(f"/api/billing/payments/{p['id']}/").status_code, 403)


class PharmacyLabInventoryTests(HospitalTestCase):
    def setUp(self):
        self.med = Medicine.objects.create(code="M1", brand_name="Para", generic_name="Paracetamol", unit_price=2, reorder_level=10)
        today = timezone.localdate()
        self.b_late = MedicineBatch.objects.create(medicine=self.med, batch_number="B2", expiry_date=today + timedelta(days=400), quantity_received=50, quantity_available=50, mrp=2)
        self.b_early = MedicineBatch.objects.create(medicine=self.med, batch_number="B1", expiry_date=today + timedelta(days=100), quantity_received=20, quantity_available=20, mrp=2)
        self.b_expired = MedicineBatch.objects.create(medicine=self.med, batch_number="B0", expiry_date=today - timedelta(days=1), quantity_received=100, quantity_available=100, mrp=2)

    def issue(self, qty, **extra):
        return self.as_role(Role.DOCTOR).post("/api/pharmacy/prescriptions/issue/", {"patient": self.patient.pk, "items": [{"medicine": self.med.pk, "dosage": "1 tab", "frequency": "TDS", "duration_days": 3, "quantity": qty}], **extra})

    def test_fefo_dispense_skips_expired_and_updates_stock(self):
        rx = self.issue(30)
        self.assertEqual(rx.status_code, 201, rx.data)
        item = rx.data["items"][0]["id"]
        d = self.as_role(Role.PHARMACIST).post("/api/pharmacy/dispenses/create/", {"prescription": rx.data["id"], "lines": [{"prescription_item": item, "quantity": 30}]})
        self.assertEqual(d.status_code, 201, d.data)
        for b in (self.b_late, self.b_early, self.b_expired):
            b.refresh_from_db()
        self.assertEqual((self.b_early.quantity_available, self.b_late.quantity_available, self.b_expired.quantity_available), (0, 40, 100))
        self.assertEqual(Decimal(d.data["total_amount"]), Decimal("60"))
        inv = Invoice.objects.get(patient=self.patient, invoice_type="pharmacy")
        self.assertEqual(inv.total_amount, Decimal("60.00"))

    def test_insufficient_stock_and_over_dispense_rejected(self):
        rx = self.issue(500)
        item = rx.data["items"][0]["id"]
        r = self.as_role(Role.PHARMACIST).post("/api/pharmacy/dispenses/create/", {"prescription": rx.data["id"], "lines": [{"prescription_item": item, "quantity": 500}]})
        self.assertEqual(r.status_code, 400)
        self.b_late.refresh_from_db()
        self.assertEqual(self.b_late.quantity_available, 50)  # rolled back
        small = self.issue(5)
        i2 = small.data["items"][0]["id"]
        self.assertEqual(self.as_role(Role.PHARMACIST).post("/api/pharmacy/dispenses/create/", {"prescription": small.data["id"], "lines": [{"prescription_item": i2, "quantity": 6}]}).status_code, 400)

    def test_allergy_conflict_blocks_unless_overridden(self):
        Allergy.objects.create(patient=self.patient, allergen="Paracetamol", severity="severe")
        blocked = self.issue(10)
        self.assertEqual(blocked.status_code, 400)
        self.assertIn("allergy_warnings", blocked.data)
        self.assertEqual(self.issue(10, override_allergy=True).status_code, 201)

    def test_return_restocks_and_credits_invoice(self):
        rx = self.issue(10)
        d = self.as_role(Role.PHARMACIST).post("/api/pharmacy/dispenses/create/", {"prescription": rx.data["id"], "lines": [{"prescription_item": rx.data["items"][0]["id"], "quantity": 10}]}).data
        di = self.as_role(Role.PHARMACIST).get(f"/api/pharmacy/dispense-items/?dispense={d['id']}").data["results"][0]["id"]
        r = self.as_role(Role.PHARMACIST).post("/api/pharmacy/returns/create/", {"dispense_item": di, "quantity": 4, "reason": "wrong strength"})
        self.assertEqual(r.status_code, 201, r.data)
        self.b_early.refresh_from_db(); self.assertEqual(self.b_early.quantity_available, 14)
        self.assertEqual(Invoice.objects.get(patient=self.patient, invoice_type="pharmacy").total_amount, Decimal("12.00"))
        self.assertEqual(self.as_role(Role.PHARMACIST).post("/api/pharmacy/returns/create/", {"dispense_item": di, "quantity": 7, "reason": "x"}).status_code, 400)

    def test_dispense_crud_is_read_only(self):
        self.assertEqual(self.as_role(Role.PHARMACIST).post("/api/pharmacy/dispenses/", {"patient": self.patient.pk}).status_code, 403)

    def test_lab_flow_flags_and_patient_visibility(self):
        test = LabTest.objects.create(code="HB", name="Haemoglobin", price=100)
        p = LabTestParameter.objects.create(test=test, name="Hb", unit="g/dL", ref_low=12, ref_high=16, critical_low=7, critical_high=20)
        doc, lab = self.as_role(Role.DOCTOR), self.as_role(Role.LAB_TECHNICIAN)
        o = doc.post("/api/laboratory/lab-orders/place/", {"patient": self.patient.pk, "tests": [test.pk]})
        self.assertEqual(o.status_code, 201, o.data)
        oid = o.data["id"]
        item = lab.get(f"/api/laboratory/lab-orders/{oid}/results/").data["parameters"][0]["order_item"]
        self.assertEqual(lab.post(f"/api/laboratory/lab-orders/{oid}/results/", {"results": [{"order_item": item, "parameter": p.pk, "value": "10"}]}).status_code, 400)  # before sample
        self.assertEqual(lab.post(f"/api/laboratory/lab-orders/{oid}/collect-sample/").status_code, 200)
        self.assertEqual(lab.post(f"/api/laboratory/lab-orders/{oid}/results/", {"results": [{"order_item": item, "parameter": p.pk, "value": "6.5"}]}).status_code, 200)
        flags = lab.get(f"/api/laboratory/lab-results/").data["results"]
        self.assertEqual(flags[0]["flag"], "critical")
        patient = self.as_role(Role.PATIENT)
        self.assertEqual(patient.get(f"/api/laboratory/lab-orders/{oid}/pdf/").status_code, 404)  # not verified yet
        self.assertEqual(lab.post(f"/api/laboratory/lab-orders/{oid}/verify/").status_code, 200)
        pdf = patient.get(f"/api/laboratory/lab-orders/{oid}/pdf/")
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(lab.patch(f"/api/laboratory/lab-results/{flags[0]['id']}/", {"value": "14"}).status_code, 400)  # verified results are locked
        self.assertTrue(self.users[Role.DOCTOR].notifications.filter(level="critical").exists())

    def test_inventory_stock_rules_and_goods_receipt(self):
        inv = self.as_role(Role.INVENTORY_MANAGER)
        item = InventoryItem.objects.create(code="G1", name="Gloves", quantity_on_hand=10, reorder_level=5, unit_cost=10)
        self.assertEqual(inv.post("/api/inventory/stock/move/", {"item": item.pk, "txn_type": "out", "quantity": 11}).status_code, 400)
        self.assertEqual(inv.post("/api/inventory/stock/move/", {"item": item.pk, "txn_type": "out", "quantity": 6}).status_code, 201)
        item.refresh_from_db(); self.assertEqual(item.quantity_on_hand, 4)
        self.assertIn("G1", [a["code"] for a in inv.get("/api/inventory/alerts/").data["reorder"]])
        sup = Supplier.objects.create(name="S")
        po = PurchaseOrder.objects.create(supplier=sup, status="ordered")
        poi = PurchaseOrderItem.objects.create(purchase_order=po, item=item, quantity=20, unit_cost=10)
        self.assertEqual(inv.post(f"/api/inventory/purchase-orders/{po.pk}/receive/", {"lines": [{"po_item": poi.pk, "quantity": 25}]}).status_code, 400)
        self.assertEqual(inv.post(f"/api/inventory/purchase-orders/{po.pk}/receive/", {"lines": [{"po_item": poi.pk, "quantity": 12}]}).status_code, 201)
        po.refresh_from_db(); item.refresh_from_db()
        self.assertEqual((po.status, item.quantity_on_hand), ("partially_received", 16))
        self.assertEqual(inv.post(f"/api/inventory/purchase-orders/{po.pk}/receive/", {"lines": [{"po_item": poi.pk, "quantity": 8}]}).status_code, 201)
        po.refresh_from_db(); self.assertEqual(po.status, "received")
        self.assertEqual(self.as_role(Role.NURSE).post("/api/inventory/stock/move/", {"item": item.pk, "txn_type": "in", "quantity": 1}).status_code, 403)


class TheatreEmergencyTests(HospitalTestCase):
    def test_ot_overlap_rules_and_checklist(self):
        room = OTRoom.objects.create(code="OT", name="OT")
        doc = self.as_role(Role.DOCTOR)
        start = timezone.now() + timedelta(days=1)
        body = {"patient": self.patient.pk, "procedure_name": "Appendectomy", "ot_room": room.pk, "surgeon": self.doctor.pk, "scheduled_start": start.isoformat(), "scheduled_end": (start + timedelta(hours=2)).isoformat()}
        first = doc.post("/api/operation_theatre/surgeries/", body)
        self.assertEqual(first.status_code, 201, first.data)
        clash = doc.post("/api/operation_theatre/surgeries/", {**body, "patient": self.other_patient.pk, "scheduled_start": (start + timedelta(hours=1)).isoformat(), "scheduled_end": (start + timedelta(hours=3)).isoformat()})
        self.assertEqual(clash.status_code, 400)
        self.assertEqual(doc.post(f"/api/operation_theatre/surgeries/{first.data['id']}/action/", {"action": "start"}).status_code, 400)  # checklist missing
        flags = dict(consent_signed=True, fasting_confirmed=True, site_marked=True, allergies_checked=True, investigations_reviewed=True, anaesthesia_cleared=True)
        self.assertEqual(doc.post("/api/operation_theatre/pre-operative-checklists/", {"surgery": first.data["id"], **flags}).status_code, 201)
        started = doc.post(f"/api/operation_theatre/surgeries/{first.data['id']}/action/", {"action": "start"})
        self.assertEqual(started.status_code, 200, started.data)
        done = doc.post(f"/api/operation_theatre/surgeries/{first.data['id']}/action/", {"action": "complete"})
        self.assertEqual(done.data["status"], "completed")

    def test_emergency_triage_and_conversion(self):
        rec, doc = self.as_role(Role.RECEPTIONIST), self.as_role(Role.DOCTOR)
        case = rec.post("/api/emergency/emergency-cases/", {"unidentified_name": "Unknown male", "chief_complaint": "Road accident"})
        self.assertEqual(case.status_code, 201, case.data)
        cid = case.data["id"]
        self.assertEqual(rec.post("/api/emergency/emergency-cases/", {"chief_complaint": "x"}).status_code, 400)
        self.assertEqual(doc.post(f"/api/emergency/emergency-cases/{cid}/triage/", {"triage_level": 1, "pulse_bpm": 130}).status_code, 201)
        self.assertEqual(doc.post(f"/api/emergency/emergency-cases/{cid}/assign-doctor/", {"doctor": self.doctor.pk}).status_code, 200)
        self.assertEqual(rec.post(f"/api/emergency/emergency-cases/{cid}/allocate-bed/", {"bed": self.bed1.pk}).status_code, 200)
        self.bed1.refresh_from_db(); self.assertEqual(self.bed1.status, "reserved")
        no_patient = doc.post(f"/api/emergency/emergency-cases/{cid}/convert-to-admission/", {})
        self.assertEqual(no_patient.status_code, 400)
        ok = doc.post(f"/api/emergency/emergency-cases/{cid}/convert-to-admission/", {"patient": self.other_patient.pk})
        self.assertEqual(ok.status_code, 201, ok.data)
        self.bed1.refresh_from_db(); self.assertEqual(self.bed1.status, "occupied")
        self.assertEqual(Admission.objects.get(pk=ok.data["id"]).admission_type, "emergency")
        self.assertTrue(self.users[Role.DOCTOR].notifications.exists())


class ReportDashboardTests(HospitalTestCase):
    def test_every_report_runs_for_admin(self):
        c = self.as_role(Role.HOSPITAL_ADMIN)
        for r in c.get("/api/reports/").data:
            resp = c.get(f"/api/reports/{r['key']}/")
            self.assertEqual(resp.status_code, 200, f"{r['key']}: {resp.data}")
        self.assertEqual(c.get("/api/reports/revenue/?from=2026-02-01&to=2026-01-01").status_code, 400)

    def test_dashboard_for_each_role(self):
        for role, _ in Role.CHOICES:
            r = self.as_role(role).get("/api/reports/dashboard/")
            self.assertEqual(r.status_code, 200, f"{role}: {r.data}")
            self.assertTrue(r.data["cards"], role)
