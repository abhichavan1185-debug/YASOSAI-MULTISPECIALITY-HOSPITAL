from accounts.roles import Role

from .base import HospitalTestCase


class AuthTests(HospitalTestCase):
    def test_login_returns_tokens_and_user(self):
        r = self.client.post("/api/auth/login/", {"username": "t_doctor", "password": self.PASSWORD})
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.data)
        self.assertEqual(r.data["user"]["role"], Role.DOCTOR)

    def test_wrong_password_rejected(self):
        self.assertEqual(self.client.post("/api/auth/login/", {"username": "t_doctor", "password": "nope"}).status_code, 401)

    def test_unauthenticated_blocked(self):
        for url in ["/api/patients/patients/", "/api/billing/invoices/", "/api/reports/dashboard/", "/api/ai/status/"]:
            self.assertEqual(self.client.get(url).status_code, 401, url)

    def test_logout_blacklists_refresh(self):
        r = self.client.post("/api/auth/login/", {"username": "t_nurse", "password": self.PASSWORD})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        self.assertEqual(self.client.post("/api/auth/logout/", {"refresh": r.data["refresh"]}).status_code, 204)
        self.client.credentials()
        self.assertEqual(self.client.post("/api/auth/refresh/", {"refresh": r.data["refresh"]}).status_code, 401)


class RolePermissionTests(HospitalTestCase):
    def test_nurse_cannot_create_invoice(self):
        r = self.as_role(Role.NURSE).post("/api/billing/invoices/", {"patient": self.patient.pk, "invoice_type": "opd"})
        self.assertEqual(r.status_code, 403)

    def test_receptionist_cannot_read_revenue_report(self):
        self.assertEqual(self.as_role(Role.RECEPTIONIST).get("/api/reports/revenue/").status_code, 403)
        self.assertEqual(self.as_role(Role.ACCOUNTANT).get("/api/reports/revenue/").status_code, 200)

    def test_patient_sees_only_own_record(self):
        r = self.as_role(Role.PATIENT).get("/api/patients/patients/")
        ids = [p["id"] for p in self.results(r)]
        self.assertEqual(ids, [self.patient.pk])
        self.assertEqual(self.as_role(Role.PATIENT).get(f"/api/patients/patients/{self.other_patient.pk}/").status_code, 404)

    def test_patient_cannot_write_patients(self):
        self.assertEqual(self.as_role(Role.PATIENT).patch(f"/api/patients/patients/{self.patient.pk}/", {"city": "X"}).status_code, 403)

    def test_only_admins_manage_users(self):
        self.assertEqual(self.as_role(Role.DOCTOR).get("/api/auth/users/").status_code, 403)
        self.assertEqual(self.as_role(Role.HOSPITAL_ADMIN).get("/api/auth/users/").status_code, 200)

    def test_hospital_admin_cannot_create_super_admin(self):
        r = self.as_role(Role.HOSPITAL_ADMIN).post("/api/auth/users/", {"username": "x1", "email": "x1@example.invalid", "role": Role.SUPER_ADMIN, "password": "Str0ng!Pass99"})
        self.assertEqual(r.status_code, 403)

    def test_patient_cannot_see_other_patient_invoices(self):
        from billing.models import Invoice
        inv = Invoice.objects.create(patient=self.other_patient, invoice_type="opd")
        r = self.as_role(Role.PATIENT).get(f"/api/billing/invoices/{inv.pk}/")
        self.assertEqual(r.status_code, 404)

    def test_patient_id_generated_and_unique(self):
        r = self.as_role(Role.RECEPTIONIST).post("/api/patients/patients/", {"first_name": "New", "last_name": "P", "date_of_birth": "2000-02-02", "gender": "male", "phone": "9111111111"})
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.data["patient_id"].startswith("YH"))
        dup = self.as_role(Role.RECEPTIONIST).post("/api/patients/patients/", {"first_name": "New", "last_name": "P", "date_of_birth": "2000-02-02", "gender": "male", "phone": "9111111111"})
        self.assertEqual(dup.status_code, 400)  # duplicate identity rejected

    def test_future_dob_rejected(self):
        r = self.as_role(Role.RECEPTIONIST).post("/api/patients/patients/", {"first_name": "F", "date_of_birth": "2999-01-01", "gender": "male", "phone": "9222222222"})
        self.assertEqual(r.status_code, 400)

    def test_schema_endpoint_respects_role(self):
        r = self.as_role(Role.NURSE).get("/api/meta/resources/")
        keys = {x["key"] for x in r.data}
        self.assertIn("patients/patients", keys)
        self.assertNotIn("billing/invoices", keys)
        self.assertNotIn("accounts/users", keys)
