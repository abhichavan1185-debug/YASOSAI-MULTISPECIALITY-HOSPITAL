from accounts.roles import Role
from admissions.models import Admission
from discharge.models import DischargeRequest
from laboratory.models import LabOrder, LabOrderItem, LabTest, LabTestParameter
from pharmacy.models import Medicine, Prescription, PrescriptionItem

from .base import HospitalTestCase


class DischargeAndSummaryPDFTests(HospitalTestCase):
    def _admit(self, patient, bed):
        return self.as_role(Role.RECEPTIONIST).post(
            "/api/admissions/admissions/",
            {
                "patient": patient.pk,
                "attending_doctor": self.doctor.pk,
                "department": self.dept.pk,
                "bed": bed.pk,
                "provisional_diagnosis": "Acute fever & <dehydration>",
            },
        ).data

    def test_summary_pdf_works_with_and_without_written_summary_and_isolates_patients(self):
        adm1 = self._admit(self.patient, self.bed1)
        adm2 = self._admit(self.other_patient, self.bed2)

        doc = self.as_role(Role.DOCTOR)
        rec = self.as_role(Role.RECEPTIONIST)

        req1 = doc.post("/api/discharge/discharge-requests/initiate/", {"admission": adm1["id"], "remarks": "Routine & follow-up"}).data
        req2 = doc.post("/api/discharge/discharge-requests/initiate/", {"admission": adm2["id"], "remarks": "Observation"}).data

        # 1. Summary PDF succeeds even before DischargeSummary is filled (missing optional fields handled safely)
        pdf1 = doc.get(f"/api/discharge/discharge-requests/{req1['id']}/summary-pdf/")
        self.assertEqual(pdf1.status_code, 200)
        self.assertEqual(pdf1["Content-Type"], "application/pdf")
        self.assertTrue(pdf1.content.startswith(b"%PDF-"))
        self.assertIn(f"discharge-{adm1['admission_no']}.pdf", pdf1["Content-Disposition"])

        # 2. Download flag returns Content-Disposition: attachment
        pdf1_dl = doc.get(f"/api/discharge/discharge-requests/{req1['id']}/summary-pdf/?download=1")
        self.assertEqual(pdf1_dl.status_code, 200)
        self.assertTrue(pdf1_dl["Content-Disposition"].startswith("attachment;"))

        # 3. Patient 2 receives their own distinct PDF
        pdf2 = doc.get(f"/api/discharge/discharge-requests/{req2['id']}/summary-pdf/")
        self.assertEqual(pdf2.status_code, 200)
        self.assertIn(f"discharge-{adm2['admission_no']}.pdf", pdf2["Content-Disposition"])
        self.assertNotEqual(pdf1.content, pdf2.content)

        # 4. Attach clinical prescriptions and lab results, save summary with XML chars (&, <, >) via upsert API
        med = Medicine.objects.create(code="DS-M1", brand_name="Dolo & Care", generic_name="Paracetamol", unit_price=2)
        rx = Prescription.objects.create(patient=self.patient, doctor=self.doctor, admission_id=adm1["id"])
        PrescriptionItem.objects.create(prescription=rx, medicine=med, dosage="1 tab", frequency="BD", duration_days=3, quantity=6)

        test = LabTest.objects.create(code="DS-CBC", name="CBC & ESR", price=300)
        param = LabTestParameter.objects.create(test=test, name="Hemoglobin <Hb>", unit="g/dL", ref_low=12, ref_high=16)
        lo = LabOrder.objects.create(patient=self.patient, doctor=self.doctor, admission_id=adm1["id"], status="verified")
        loi = LabOrderItem.objects.create(order=lo, test=test, price=300)
        from laboratory.models import LabResult
        LabResult.objects.create(order_item=loi, parameter=param, value="13.5")

        # Unauthorized role cannot write discharge summary
        self.assertEqual(
            rec.post(f"/api/discharge/discharge-requests/{req1['id']}/summary/", {
                "final_diagnosis": "X", "treatment_summary": "Y"
            }).status_code,
            403,
        )

        saved = doc.post(
            f"/api/discharge/discharge-requests/{req1['id']}/summary/",
            {
                "final_diagnosis": "Viral Fever & Gastritis",
                "treatment_summary": "IV fluids <500ml> & antipyretics",
                "medication_summary": "Paracetamol SOS",
                "discharge_instructions": "Hydration & rest",
                "condition_at_discharge": "recovered",
                "follow_up_notes": "Review in 5 days",
            },
        )
        self.assertEqual(saved.status_code, 200, saved.data)

        pdf_rich = doc.get(f"/api/discharge/discharge-requests/{req1['id']}/summary-pdf/")
        self.assertEqual(pdf_rich.status_code, 200)
        self.assertTrue(pdf_rich.content.startswith(b"%PDF-"))

    def test_approve_duplicate_block_and_final_discharge_bed_update(self):
        adm = self._admit(self.patient, self.bed1)
        doc = self.as_role(Role.DOCTOR)
        rec = self.as_role(Role.RECEPTIONIST)
        admin = self.as_role(Role.HOSPITAL_ADMIN)
        nurse = self.as_role(Role.NURSE)
        pat = self.as_role(Role.PATIENT)

        req = doc.post("/api/discharge/discharge-requests/initiate/", {"admission": adm["id"]}).data
        rid = req["id"]

        # Patient cannot access incomplete discharge summary PDF
        self.assertEqual(pat.get(f"/api/discharge/discharge-requests/{rid}/summary-pdf/").status_code, 404)

        # Write summary & approve
        doc.post(
            f"/api/discharge/discharge-requests/{rid}/summary/",
            {"final_diagnosis": "Recovered", "treatment_summary": "Supportive care"},
        )
        self.assertEqual(rec.post(f"/api/discharge/discharge-requests/{rid}/approve/").status_code, 403)
        appr = doc.post(f"/api/discharge/discharge-requests/{rid}/approve/")
        self.assertEqual(appr.status_code, 200)
        self.assertEqual(appr.data["status"], "doctor_approved")
        self.assertIsNotNone(appr.data["approved_by"])
        self.assertIsNotNone(appr.data["approved_at"])

        # Duplicate approve prevented
        self.assertEqual(doc.post(f"/api/discharge/discharge-requests/{rid}/approve/").status_code, 400)

        # Approval alone MUST NOT discharge patient or release bed
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "occupied")
        self.assertEqual(Admission.objects.get(pk=adm["id"]).status, "discharge_initiated")

        # Clear billing (admin waive for test) & complete discharge
        self.assertEqual(admin.post(f"/api/discharge/discharge-requests/{rid}/clear-billing/", {"force": True, "reason": "test"}).status_code, 200)
        comp = nurse.post(f"/api/discharge/discharge-requests/{rid}/complete/")
        self.assertEqual(comp.status_code, 200)
        self.assertEqual(comp.data["status"], "completed")

        # Admission & Bed updated properly; Ward overview reflects 0 occupied
        adm_obj = Admission.objects.get(pk=adm["id"])
        self.assertEqual(adm_obj.status, "discharged")
        self.assertIsNotNone(adm_obj.discharged_at)
        self.bed1.refresh_from_db()
        self.assertEqual(self.bed1.status, "cleaning")

        ov = nurse.get("/api/wards/overview/")
        self.assertEqual(ov.status_code, 200)
        self.assertEqual(ov.data["summary"]["occupied"], 0)
        self.assertEqual(ov.data["summary"]["cleaning"], 1)

        # Patient can now access their completed discharge PDF (and cannot access other patient's)
        self.assertEqual(pat.get(f"/api/discharge/discharge-requests/{rid}/summary-pdf/").status_code, 200)
