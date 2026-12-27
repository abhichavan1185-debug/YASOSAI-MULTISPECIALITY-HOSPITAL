import re

from django.utils import timezone
from rest_framework import serializers

from accounts.roles import Role


class PatientRules:
    PHONE_RE = re.compile(r"^[+0-9][0-9 \-]{6,18}$")

    @classmethod
    def validate(cls, attrs, instance=None):
        dob = attrs.get("date_of_birth")
        if dob and dob > timezone.localdate():
            raise serializers.ValidationError({"date_of_birth": "Date of birth cannot be in the future."})
        phone = attrs.get("phone")
        if phone and not cls.PHONE_RE.match(phone):
            raise serializers.ValidationError({"phone": "Enter a valid phone number."})
        user = attrs.get("user")
        if user and user.role != Role.PATIENT:
            raise serializers.ValidationError({"user": "Linked login must have the Patient role."})
