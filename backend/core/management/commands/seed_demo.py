"""Creates DEVELOPMENT fixtures only (fictional people, demo catalogue data). Refuses to run when DEBUG is False."""
import os
from datetime import date, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import User
from accounts.roles import Role

PASSWORD_ENV = "DEV_SEED_PASSWORD"


class Command(BaseCommand):
    help = "Seed development fixtures (fictional demo data, NOT real patient records)."

    def handle(self, *args, **opts):
        if not settings.DEBUG:
            raise CommandError("seed_demo only runs with DJANGO_DEBUG=True.")
        self.password = os.environ.get(PASSWORD_ENV, "Dev@12345")
        self.users()
        self.catalogues()
        self.stdout.write(self.style.SUCCESS("Development fixtures ready. Usernames are printed below (password = $DEV_SEED_PASSWORD or Dev@12345):"))
        for u in User.objects.filter(username__startswith="dev_").order_by("username"):
            self.stdout.write(f"  {u.username:<18} {u.role}")

    # ---------------------------------------------------------------
    def make_user(self, username, role, first, last="(Dev)", superuser=False):
        u, created = User.objects.get_or_create(username=username, defaults={
            "email": f"{username}@example.invalid", "role": role, "first_name": first, "last_name": last,
            "is_staff": superuser, "is_superuser": superuser})
        if created:
            u.set_password(self.password)
            u.save()
        return u

    def users(self):
        self.make_user("dev_superadmin", Role.SUPER_ADMIN, "Super", superuser=True)
        for uname, role, first in [("dev_admin", Role.HOSPITAL_ADMIN, "Hospital Admin"), ("dev_reception", Role.RECEPTIONIST, "Reception"),
                                   ("dev_nurse", Role.NURSE, "Nurse"), ("dev_pharmacist", Role.PHARMACIST, "Pharmacist"),
                                   ("dev_lab", Role.LAB_TECHNICIAN, "Lab Tech"), ("dev_billing", Role.BILLING_EXECUTIVE, "Billing"),
                                   ("dev_accountant", Role.ACCOUNTANT, "Accountant"), ("dev_inventory", Role.INVENTORY_MANAGER, "Inventory"),
                                   ("dev_hr", Role.HR_MANAGER, "HR")]:
            self.make_user(uname, role, first)

    def catalogues(self):
        from billing.models import ServiceCharge
        from departments.models import Department
        from doctors.models import Doctor, DoctorSchedule
        from inventory.models import InventoryItem, Supplier
        from laboratory.models import LabTest, LabTestParameter
        from medical_records.models import MedicalRecord  # noqa
        from operation_theatre.models import OTRoom
        from patients.models import Allergy, Patient
        from pharmacy.models import Medicine, MedicineBatch
        from radiology.models import RadiologyStudy
        from staff.models import Shift
        from ai_assistant.models import KnowledgeDocument
        from ai_assistant.rag import KnowledgeService
        from wards.models import Bed, Ward

        depts = {}
        for code, name in [("GM", "General Medicine"), ("CARD", "Cardiology"), ("ORTH", "Orthopaedics"), ("PED", "Paediatrics"), ("OBG", "Obstetrics & Gynaecology"), ("EMER", "Emergency Medicine")]:
            depts[code], _ = Department.objects.get_or_create(code=code, defaults={"name": name})

        for uname, first, dept, spec, fee in [
            ("dev_doctor", "Asha", "GM", "Internal Medicine", 500),
            ("dev_doctor2", "Ravi", "CARD", "Cardiologist", 800),
            ("dev_doctor3", "Meera", "ORTH", "Orthopaedic Surgeon", 700),
            ("dev_doctor_ped", "Sneha", "PED", "Consultant Paediatrician", 500),
            ("dev_doctor_obg", "Anjali", "OBG", "Obstetrician & Gynaecologist", 700),
            ("dev_doctor_emer", "Vikram", "EMER", "Emergency Physician & Trauma Specialist", 600),
        ]:
            u = self.make_user(uname, Role.DOCTOR, first, "Demo")
            doc, created = Doctor.objects.get_or_create(user=u, defaults={"department": depts[dept], "specialization": spec, "registration_number": f"DEV-REG-{uname}",
                                                                          "consultation_fee": fee, "follow_up_fee": fee // 2, "qualifications": "MBBS, MD (fictional)"})
            if created:
                for wd in range(0, 7):
                    DoctorSchedule.objects.create(doctor=doc, weekday=wd, start_time=time(9, 0), end_time=time(18, 0), slot_minutes=15)

        for code, name, wtype, beds, rate, nurse in [("GEN", "General Ward A", "general", 10, 1500, 300), ("PVT", "Private Rooms", "private", 6, 4000, 500), ("ICU", "Intensive Care Unit", "icu", 4, 9000, 1500)]:
            ward, created = Ward.objects.get_or_create(code=code, defaults={"name": name, "ward_type": wtype, "floor": "1"})
            if created:
                for i in range(1, beds + 1):
                    Bed.objects.create(ward=ward, bed_number=f"{code}-{i:02d}", daily_charge=rate, nursing_charge_per_day=nurse)

        cbc, created = LabTest.objects.get_or_create(code="CBC", defaults={"name": "Complete Blood Count", "category": "Haematology", "price": 350})
        if created:
            for n, u, lo, hi, cl, ch in [("Haemoglobin", "g/dL", 12, 16, 7, 20), ("WBC Count", "10^3/uL", 4, 11, 2, 30), ("Platelets", "10^3/uL", 150, 410, 50, 1000)]:
                LabTestParameter.objects.create(test=cbc, name=n, unit=u, ref_low=lo, ref_high=hi, critical_low=cl, critical_high=ch)
        glu, created = LabTest.objects.get_or_create(code="FBS", defaults={"name": "Fasting Blood Sugar", "category": "Biochemistry", "price": 120})
        if created:
            LabTestParameter.objects.create(test=glu, name="Glucose (Fasting)", unit="mg/dL", ref_low=70, ref_high=100, critical_low=40, critical_high=400)
        for code, name, mod, part, price in [("XR-CHEST", "X-ray Chest PA", "xray", "Chest", 400), ("US-ABD", "Ultrasound Abdomen", "ultrasound", "Abdomen", 900), ("CT-HEAD", "CT Head", "ct", "Head", 3500), ("MRI-KNEE", "MRI Knee", "mri", "Knee", 6000)]:
            RadiologyStudy.objects.get_or_create(code=code, defaults={"name": name, "modality": mod, "body_part": part, "price": price})

        sup, _ = Supplier.objects.get_or_create(name="Demo Medical Supplies Pvt Ltd", defaults={"contact_person": "Dev Contact"})
        for code, brand, generic, form, strength, price in [("MED-PARA500", "Paracetamol Demo", "Paracetamol", "tablet", "500 mg", 2), ("MED-AMOX500", "Amoxil Demo", "Amoxicillin", "capsule", "500 mg", 8),
                                                            ("MED-METF500", "Glycomet Demo", "Metformin", "tablet", "500 mg", 3), ("MED-ORS", "ORS Demo", "Oral rehydration salts", "other", "", 15)]:
            med, created = Medicine.objects.get_or_create(code=code, defaults={"brand_name": brand, "generic_name": generic, "form": form, "strength": strength, "unit_price": price,
                                                                              "reorder_level": 50, "requires_prescription": code != "MED-ORS"})
            if created:
                MedicineBatch.objects.create(medicine=med, batch_number=f"DEV-{code[-4:]}-01", expiry_date=date.today() + timedelta(days=540), quantity_received=500, quantity_available=500, mrp=price, purchase_price=price * 0.7, supplier=sup)
        for code, name, cat in [("GLOVE-M", "Examination Gloves (M) box", "consumable"), ("SYR-5", "Syringe 5 ml", "consumable"), ("BP-MON", "BP Monitor", "equipment")]:
            InventoryItem.objects.get_or_create(code=code, defaults={"name": name, "category": cat, "quantity_on_hand": 100 if cat != "equipment" else 5, "reorder_level": 20, "unit_cost": 50})
        for code, name, cat, price in [("CHG-ADMIT", "Admission registration", "other", 300), ("CHG-DRESS", "Dressing / minor procedure", "procedure", 250)]:
            ServiceCharge.objects.get_or_create(code=code, defaults={"name": name, "category": cat, "price": price})
        for name, s, e in [("Morning", time(7), time(15)), ("Evening", time(15), time(23)), ("Night", time(23), time(7))]:
            Shift.objects.get_or_create(name=name, defaults={"start_time": s, "end_time": e})
        OTRoom.objects.get_or_create(code="OT1", defaults={"name": "Operation Theatre 1", "floor": "2"})
        OTRoom.objects.get_or_create(code="OT2", defaults={"name": "Operation Theatre 2", "floor": "2"})

        pu = self.make_user("dev_patient", Role.PATIENT, "Demo", "Patient One")
        for first, last, g, y in [("Demo", "Patient One", "female", 1990), ("Demo", "Patient Two", "male", 1975)]:
            p, created = Patient.objects.get_or_create(first_name=first, last_name=last, date_of_birth=date(y, 6, 15), phone="9000000001" if last.endswith("One") else "9000000002",
                                                       defaults={"gender": g, "blood_group": "O+", "city": "Hyderabad (demo)"})
            if last.endswith("One") and p.user_id is None:
                p.user = pu
                p.save()
                Allergy.objects.get_or_create(patient=p, allergen="Penicillin", defaults={"severity": "severe", "reaction": "Rash (demo data)"})

        if not KnowledgeDocument.objects.exists():
            docs = [("Visiting hours policy (demo)", "policy", "General ward visiting hours are 4 PM to 6 PM. Only two visitors per patient at a time. ICU visits are limited to 15 minutes and require nurse approval. Children under 12 are not permitted in ICU."),
                    ("Discharge procedure (demo)", "sop", "Discharge requires doctor approval, a completed discharge summary, and clearance of all outstanding bills. After discharge the bed moves to cleaning status before it becomes available again."),
                    ("Medication safety (demo)", "sop", "Always check patient allergies before dispensing. Verify drug name, strength and expiry. Return of dispensed medicines is accepted within 7 days if packaging is intact.")]
            for title, cat, content in docs:
                KnowledgeService.index(KnowledgeDocument.objects.create(title=title, category=cat, content=content))
