from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.utils import timezone

from accounts.roles import Role
from ai_assistant.models import AIAuditLog, KnowledgeDocument
from ai_assistant.rag import KnowledgeService
from appointments.models import Appointment
from patients.models import Patient

from .base import HospitalTestCase

NO_KEY = override_settings(AI_SETTINGS={"PROVIDER": "x", "BASE_URL": "", "API_KEY": "", "CHAT_MODEL": "", "EMBEDDING_MODEL": "", "MAX_TOOL_ROUNDS": 5})


@NO_KEY
class AIAgentTests(HospitalTestCase):
    def ask(self, role, text, **kw):
        return self.as_role(role).post("/api/ai/chat/", {"content": text, **kw})

    def test_answers_from_live_database(self):
        r = self.ask(Role.HOSPITAL_ADMIN, "How many patients registered today?")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertIn("2 patient", r.data["reply"]["content"])  # the two created in setup
        self.assertTrue(r.data["reply"]["is_ai_generated"])
        self.assertTrue(AIAuditLog.objects.filter(tool_name="patients_registered", allowed=True).exists())

    def test_beds_and_admitted(self):
        a = self.ask(Role.NURSE, "Which beds are available?")
        self.assertIn("2 bed", a.data["reply"]["content"])
        b = self.ask(Role.NURSE, "How many patients are currently admitted?")
        self.assertIn("0 patient", b.data["reply"]["content"])

    def test_tool_permissions_enforced_for_role(self):
        r = self.ask(Role.NURSE, "What is today's total revenue?")
        self.assertNotIn("collected", r.data["reply"]["content"])
        status = self.as_role(Role.NURSE).get("/api/ai/status/").data
        self.assertNotIn("revenue_summary", status["tools"])
        self.assertIn("revenue_summary", self.as_role(Role.ACCOUNTANT).get("/api/ai/status/").data["tools"])

    def test_denied_direct_tool_execution_is_audited(self):
        from ai_assistant.tools import ToolRegistry
        out = ToolRegistry.execute(self.users[Role.RECEPTIONIST], "revenue_summary", {})
        self.assertIn("error", out)
        self.assertTrue(AIAuditLog.objects.filter(tool_name="revenue_summary", allowed=False).exists())
        self.assertIn("error", ToolRegistry.execute(self.users[Role.DOCTOR], "drop_all_tables", {}))

    def test_patient_cannot_read_patient_summaries(self):
        r = self.ask(Role.PATIENT, f"Give me a summary of {self.other_patient.patient_id}")
        self.assertNotIn(self.other_patient.first_name + " " + self.other_patient.last_name, r.data["reply"]["content"])

    def test_patient_summary_for_doctor_is_audited(self):
        r = self.ask(Role.DOCTOR, f"summary for {self.patient.patient_id}")
        self.assertIn(self.patient.patient_id, r.data["reply"]["content"])
        self.assertIn("not a diagnosis", r.data["reply"]["content"])
        from accounts.models import AuditLog
        self.assertTrue(AuditLog.objects.filter(action="ai_read_record").exists())

    def test_booking_requires_human_confirmation(self):
        from ai_assistant.tools import ToolRegistry
        day = self.future_day()
        slots = [s for s in __import__("appointments.services", fromlist=["x"]).AppointmentService.available_slots(self.doctor, day) if s["available"]]
        s = slots[0]
        user = self.users[Role.RECEPTIONIST]
        out = ToolRegistry.execute(user, "propose_book_appointment", {"patient_id": self.patient.patient_id, "doctor_id": self.doctor.pk, "date": str(day), "start_time": s["start_time"], "end_time": s["end_time"]})
        self.assertTrue(out["requires_confirmation"])
        self.assertEqual(Appointment.objects.count(), 0)  # nothing booked yet
        other = self.as_role(Role.DOCTOR).post(f"/api/ai/actions/{out['pending_action_id']}/confirm/")
        self.assertEqual(other.status_code, 404)  # not the requester
        ok = self.as_role(Role.RECEPTIONIST).post(f"/api/ai/actions/{out['pending_action_id']}/confirm/")
        self.assertEqual(ok.status_code, 200, ok.data)
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertEqual(self.as_role(Role.RECEPTIONIST).post(f"/api/ai/actions/{out['pending_action_id']}/confirm/").status_code, 400)

    def test_rag_retrieves_policy(self):
        KnowledgeService.index(KnowledgeDocument.objects.create(title="Visiting", content="General ward visiting hours are 4 PM to 6 PM with two visitors."))
        KnowledgeService.index(KnowledgeDocument.objects.create(title="Laundry", content="Linen is changed daily in all wards by housekeeping."))
        r = self.ask(Role.RECEPTIONIST, "What are the visiting hours policy?")
        self.assertIn("4 PM to 6 PM", r.data["reply"]["content"])

    def test_only_admins_manage_knowledge_base(self):
        body = {"title": "T", "content": "c", "category": "policy"}
        self.assertEqual(self.as_role(Role.NURSE).post("/api/ai/knowledge-documents/", body).status_code, 403)
        self.assertEqual(self.as_role(Role.HOSPITAL_ADMIN).post("/api/ai/knowledge-documents/", body).status_code, 201)

    def test_input_validation_and_conversation_isolation(self):
        self.assertEqual(self.ask(Role.DOCTOR, "  ").status_code, 400)
        self.assertEqual(self.ask(Role.DOCTOR, "x" * 2001).status_code, 400)
        conv = self.ask(Role.DOCTOR, "hello").data["conversation"]
        self.assertEqual(self.as_role(Role.NURSE).get(f"/api/ai/conversations/{conv}/").status_code, 404)

    def test_provider_failure_is_handled(self):
        with mock.patch("ai_assistant.agent.ProviderFactory.get") as get:
            get.return_value.name = "broken"
            get.return_value.chat.side_effect = RuntimeError("network down")
            r = self.ask(Role.DOCTOR, "hello")
        self.assertEqual(r.status_code, 200)
        self.assertIn("unavailable", r.data["reply"]["content"])
        self.assertTrue(AIAuditLog.objects.filter(event="error").exists())


    def test_propose_and_confirm_register_patient(self):
        from ai_assistant.tools import ToolRegistry

        user = self.users[Role.RECEPTIONIST]
        before = Patient.objects.count()
        out = ToolRegistry.execute(user, "propose_register_patient", {
            "first_name": "Rahul",
            "last_name": "Patil",
            "phone": "9876501234",
            "gender": "male",
            "date_of_birth": "1992-05-15",
            "city": "Nanded",
        })
        self.assertTrue(out["requires_confirmation"])
        self.assertEqual(Patient.objects.count(), before)
        res = self.as_role(Role.RECEPTIONIST).post(f"/api/ai/actions/{out['pending_action_id']}/confirm/")
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(Patient.objects.count(), before + 1)
        self.assertIn("patient_id", res.data["result"])

    def test_propose_and_confirm_generate_invoice(self):
        from ai_assistant.tools import ToolRegistry
        from billing.models import Invoice

        user = self.users[Role.BILLING_EXECUTIVE]
        out = ToolRegistry.execute(user, "propose_generate_invoice", {
            "patient_id": self.patient.patient_id,
            "description": "Cardiology Consultation",
            "unit_price": 800,
            "quantity": 1,
        })
        self.assertTrue(out["requires_confirmation"])
        res = self.as_role(Role.BILLING_EXECUTIVE).post(f"/api/ai/actions/{out['pending_action_id']}/confirm/")
        self.assertEqual(res.status_code, 200, res.data)
        self.assertTrue(Invoice.objects.filter(pk=res.data["result"]["invoice_id"]).exists())

    def test_knowledge_document_upload_and_multilingual_chat(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        f = SimpleUploadedFile("who_dengue.txt", b"Dengue fever is a mosquito-borne viral infection causing high fever and low platelets.", content_type="text/plain")
        up = self.as_role(Role.HOSPITAL_ADMIN).post("/api/ai/knowledge-documents/upload/", {"file": f, "category": "medical"}, format="multipart")
        self.assertEqual(up.status_code, 201, up.data)
        self.assertGreaterEqual(up.data["chunks_indexed"], 1)

        r = self.as_role(Role.DOCTOR).post("/api/ai/chat/", {"content": "hello", "language": "mr", "context": {"module": "patients"}})
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["language"], "mr")
        status_res = self.as_role(Role.DOCTOR).get("/api/ai/status/")
        self.assertTrue(status_res.data["voice_enabled"])
        self.assertGreaterEqual(len(status_res.data["tools"]), 25)

    def test_knowledge_documents_resource_endpoint_crud_search_and_filters(self):
        # Verify unauthenticated (401) and role permissions
        self.assertEqual(self.client.get("/api/ai_assistant/knowledge-documents/").status_code, 401)
        self.assertEqual(self.as_role(Role.PATIENT).get("/api/ai_assistant/knowledge-documents/").status_code, 403)
        self.assertEqual(self.as_role(Role.NURSE).get("/api/ai_assistant/knowledge-documents/").status_code, 200)

        admin = self.as_role(Role.HOSPITAL_ADMIN)

        # Validation (400) for blank title/content
        self.assertEqual(
            admin.post("/api/ai_assistant/knowledge-documents/", {"title": "   ", "category": "policy", "content": "ok"}).status_code,
            400,
        )

        # Create active and inactive documents
        d1 = admin.post("/api/ai_assistant/knowledge-documents/", {
            "title": "Infection Control Policy",
            "category": "policy",
            "content": "Hand hygiene protocol is mandatory across ICU and wards.",
            "source_name": "NABH Manual",
            "is_active": True,
        })
        self.assertEqual(d1.status_code, 201, d1.data)
        self.assertGreaterEqual(d1.data["chunks_count"], 1)

        d2 = admin.post("/api/ai_assistant/knowledge-documents/", {
            "title": "Archived Triage Note",
            "category": "sop",
            "content": "Deprecated legacy triage workflow steps.",
            "is_active": False,
        })
        self.assertEqual(d2.status_code, 201, d2.data)
        self.assertEqual(d2.data["chunks_count"], 0)

        # GET collection + search + category filter + is_active filter
        listing = admin.get("/api/ai_assistant/knowledge-documents/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.data["count"], 2)

        by_content = admin.get("/api/ai_assistant/knowledge-documents/", {"q": "hygiene"})
        self.assertEqual(by_content.status_code, 200)
        self.assertEqual(by_content.data["count"], 1)
        self.assertEqual(by_content.data["results"][0]["id"], d1.data["id"])

        by_cat = admin.get("/api/ai_assistant/knowledge-documents/", {"category": "sop"})
        self.assertEqual(by_cat.data["count"], 1)
        self.assertEqual(by_cat.data["results"][0]["id"], d2.data["id"])

        by_active = admin.get("/api/ai_assistant/knowledge-documents/", {"is_active": "false"})
        self.assertEqual(by_active.data["count"], 1)
        self.assertEqual(by_active.data["results"][0]["id"], d2.data["id"])

        # Nurse cannot edit or delete (403)
        self.assertEqual(self.as_role(Role.NURSE).patch(f"/api/ai_assistant/knowledge-documents/{d1.data['id']}/", {"title": "Hack"}).status_code, 403)
        self.assertEqual(self.as_role(Role.NURSE).delete(f"/api/ai_assistant/knowledge-documents/{d1.data['id']}/").status_code, 403)

        # Admin can edit (deactivating clears chunks) & delete
        upd = admin.patch(f"/api/ai_assistant/knowledge-documents/{d1.data['id']}/", {"is_active": False})
        self.assertEqual(upd.status_code, 200, upd.data)
        self.assertEqual(upd.data["chunks_count"], 0)

        rm = admin.delete(f"/api/ai_assistant/knowledge-documents/{d2.data['id']}/")
        self.assertEqual(rm.status_code, 204)
        self.assertEqual(admin.get(f"/api/ai_assistant/knowledge-documents/{d2.data['id']}/").status_code, 404)

        # Verify companion resource routes exposed by ResourceRegistry also return 200
        self.assertEqual(admin.get("/api/ai_assistant/audit-logs/").status_code, 200)
        self.assertEqual(admin.get("/api/accounts/users/").status_code, 200)
        self.assertEqual(admin.get("/api/accounts/audit-logs/").status_code, 200)
