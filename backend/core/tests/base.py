from datetime import date, time, timedelta

from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from accounts.roles import Role
from departments.models import Department
from doctors.models import Doctor, DoctorSchedule
from patients.models import Patient
from wards.models import Bed, Ward


class HospitalTestCase(APITestCase):
    PASSWORD = "Test@pass123"

    @classmethod
    def setUpTestData(cls):
        cls.users = {}
        for role, _ in Role.CHOICES:
            cls.users[role] = User.objects.create_user(username=f"t_{role}", email=f"{role}@example.invalid", password=cls.PASSWORD, role=role, first_name=role.title())
        cls.dept = Department.objects.create(code="GM", name="General Medicine")
        cls.doctor = Doctor.objects.create(user=cls.users[Role.DOCTOR], department=cls.dept, specialization="Medicine", registration_number="T-1", consultation_fee=500, follow_up_fee=250)
        for wd in range(7):
            DoctorSchedule.objects.create(doctor=cls.doctor, weekday=wd, start_time=time(9), end_time=time(11), slot_minutes=15)
        cls.patient = Patient.objects.create(first_name="Test", last_name="One", date_of_birth=date(1990, 1, 1), gender="female", phone="9000000011", user=cls.users[Role.PATIENT])
        cls.other_patient = Patient.objects.create(first_name="Test", last_name="Two", date_of_birth=date(1980, 1, 1), gender="male", phone="9000000012")
        cls.ward = Ward.objects.create(code="W1", name="Ward 1")
        cls.bed1 = Bed.objects.create(ward=cls.ward, bed_number="1", daily_charge=1000, nursing_charge_per_day=200)
        cls.bed2 = Bed.objects.create(ward=cls.ward, bed_number="2", daily_charge=1000)

    def as_role(self, role):
        c = APIClient()
        c.force_authenticate(self.users[role])
        return c

    @staticmethod
    def future_day(offset=1):
        return timezone.localdate() + timedelta(days=offset)

    def results(self, resp):
        return resp.data["results"] if isinstance(resp.data, dict) and "results" in resp.data else resp.data
