from datetime import date

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from core.models import Sequence, TimeStampedModel

GENDER = [("male", "Male"), ("female", "Female"), ("other", "Other")]
BLOOD_GROUPS = [(g, g) for g in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]] + [("unknown", "Unknown")]


class Patient(TimeStampedModel):
    patient_id = models.CharField(max_length=20, unique=True, editable=False)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80, blank=True)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10, choices=GENDER)
    blood_group = models.CharField(max_length=10, choices=BLOOD_GROUPS, default="unknown")
    phone = models.CharField(max_length=20)
    alternate_phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address_line = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=80, blank=True)
    pincode = models.CharField(max_length=12, blank=True)
    marital_status = models.CharField(max_length=20, blank=True)
    occupation = models.CharField(max_length=80, blank=True)
    id_proof_type = models.CharField(max_length=40, blank=True)
    id_proof_number = models.CharField(max_length=60, blank=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="patient_profile")
    registered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["last_name", "first_name"]), models.Index(fields=["phone"])]
        constraints = [
            models.UniqueConstraint(fields=["first_name", "last_name", "date_of_birth", "phone"], name="uniq_patient_identity"),
        ]

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def age(self):
        today = date.today()
        dob = self.date_of_birth
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    def save(self, *args, **kwargs):
        if not self.patient_id:
            with transaction.atomic():
                self.patient_id = f"YH{timezone.now().year}{Sequence.next('patient'):06d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} ({self.patient_id})"


class Allergy(TimeStampedModel):
    SEVERITY = [("mild", "Mild"), ("moderate", "Moderate"), ("severe", "Severe")]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="allergies")
    allergen = models.CharField(max_length=120)
    reaction = models.CharField(max_length=200, blank=True)
    severity = models.CharField(max_length=10, choices=SEVERITY, default="mild")
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "allergies"
        constraints = [models.UniqueConstraint(fields=["patient", "allergen"], name="uniq_patient_allergen")]

    def __str__(self):
        return f"{self.allergen} ({self.patient.patient_id})"


class EmergencyContact(TimeStampedModel):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="emergency_contacts")
    name = models.CharField(max_length=120)
    relationship = models.CharField(max_length=60)
    phone = models.CharField(max_length=20)
    address = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.relationship})"


class MedicalHistoryEntry(TimeStampedModel):
    KINDS = [("chronic", "Chronic condition"), ("surgical", "Past surgery"), ("family", "Family history"),
             ("medication", "Long-term medication"), ("social", "Social/lifestyle"), ("other", "Other")]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="history_entries")
    kind = models.CharField(max_length=20, choices=KINDS, default="chronic")
    condition = models.CharField(max_length=200)
    since = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "medical history entries"

    def __str__(self):
        return f"{self.condition} ({self.patient.patient_id})"


class PatientDocument(TimeStampedModel):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(max_length=160)
    doc_type = models.CharField(max_length=60, blank=True)
    file = models.FileField(upload_to="patient_documents/%Y/%m/")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return self.title
