from datetime import datetime, timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from accounts.roles import Role
from notifications.services import NotificationService

from .models import INACTIVE_STATUSES, Appointment


class AppointmentService:
    @staticmethod
    def on_leave(doctor, day):
        return doctor.leaves.filter(status="approved", start_date__lte=day, end_date__gte=day).exists()

    @classmethod
    def available_slots(cls, doctor, day):
        if not doctor.is_available or cls.on_leave(doctor, day):
            return []
        booked = set(
            Appointment.objects.filter(doctor=doctor, appointment_date=day)
            .exclude(status__in=INACTIVE_STATUSES).values_list("start_time", flat=True)
        )
        now = timezone.localtime()
        slots = []
        for sched in doctor.schedules.filter(weekday=day.weekday(), is_active=True):
            step = timedelta(minutes=sched.slot_minutes)
            cursor = datetime.combine(day, sched.start_time)
            end = datetime.combine(day, sched.end_time)
            while cursor + step <= end:
                in_past = day < now.date() or (day == now.date() and cursor.time() <= now.time())
                slots.append({
                    "start_time": cursor.time().strftime("%H:%M:%S"),
                    "end_time": (cursor + step).time().strftime("%H:%M:%S"),
                    "available": cursor.time() not in booked and not in_past,
                })
                cursor += step
        return slots

    @classmethod
    def validate(cls, attrs, instance, user):
        def pick(name):
            return attrs.get(name, getattr(instance, name, None) if instance else None)

        doctor, department, day = pick("doctor"), pick("department"), pick("appointment_date")
        start, end = pick("start_time"), pick("end_time")
        schedule_fields = {"doctor", "appointment_date", "start_time", "end_time", "department"}
        if instance is not None and not (schedule_fields & set(attrs)):
            return
        if doctor and department and doctor.department_id != department.id:
            raise serializers.ValidationError({"department": "The selected doctor does not belong to this department."})
        if day and day < timezone.localdate():
            raise serializers.ValidationError({"appointment_date": "Appointments cannot be booked in the past."})
        if not (doctor and day and start and end):
            return
        match = [s for s in cls.available_slots(doctor, day)
                 if s["start_time"] == start.strftime("%H:%M:%S") and s["end_time"] == end.strftime("%H:%M:%S")]
        if not match:
            raise serializers.ValidationError("That time is outside the doctor's schedule (or the doctor is on leave).")
        if not match[0]["available"]:
            clash = Appointment.objects.filter(doctor=doctor, appointment_date=day, start_time=start).exclude(status__in=INACTIVE_STATUSES)
            if instance:
                clash = clash.exclude(pk=instance.pk)
            if clash.exists() or not instance:
                raise serializers.ValidationError("That slot is already booked or has passed.")

    @classmethod
    def create(cls, serializer, user):
        extra = {"created_by": user}
        if user.role == Role.PATIENT:
            profile = getattr(user, "patient_profile", None)
            if profile is None:
                raise serializers.ValidationError("Your login is not linked to a patient record.")
            extra["patient"] = profile
        try:
            with transaction.atomic():
                appt = serializer.save(**extra)
        except IntegrityError:
            raise serializers.ValidationError("That slot was just booked by someone else. Please choose another slot.")
        if appt.patient.user_id:
            NotificationService.notify(appt.patient.user, "Appointment booked",
                                       f"{appt.doctor} on {appt.appointment_date} at {appt.start_time:%H:%M}", "success", "appointment")
        return appt

    @classmethod
    def cancel(cls, appt, reason, user):
        if appt.status in ("completed", "cancelled"):
            raise serializers.ValidationError("This appointment can no longer be cancelled.")
        appt.status = "cancelled"
        appt.cancel_reason = reason[:255]
        appt.save(update_fields=["status", "cancel_reason", "updated_at"])
        if appt.patient.user_id:
            NotificationService.notify(appt.patient.user, "Appointment cancelled", f"{appt.appointment_date} {appt.start_time:%H:%M}", "warning", "appointment")
        return appt

    @classmethod
    def reschedule(cls, appt, new_date, start_time, end_time, user):
        if appt.status in ("completed", "cancelled", "checked_in"):
            raise serializers.ValidationError("This appointment cannot be rescheduled.")
        cls.validate({"appointment_date": new_date, "start_time": start_time, "end_time": end_time,
                      "doctor": appt.doctor, "department": appt.department}, None, user)
        try:
            with transaction.atomic():
                appt.status = "rescheduled"
                appt.save(update_fields=["status", "updated_at"])
                new = Appointment.objects.create(
                    patient=appt.patient, doctor=appt.doctor, department=appt.department, appointment_date=new_date,
                    start_time=start_time, end_time=end_time, status="scheduled", appointment_type=appt.appointment_type,
                    reason=appt.reason, follow_up_of=appt.follow_up_of, rescheduled_from=appt, created_by=user)
        except IntegrityError:
            raise serializers.ValidationError("That slot was just booked by someone else.")
        return new

    @classmethod
    def check_in(cls, appt, user):
        from opd.services import OPDService

        if appt.status not in ("scheduled", "confirmed"):
            raise serializers.ValidationError("Only scheduled or confirmed appointments can be checked in.")
        if appt.appointment_date != timezone.localdate():
            raise serializers.ValidationError("Check-in is only possible on the day of the appointment.")
        with transaction.atomic():
            visit = OPDService.register_from_appointment(appt, user)
            appt.status = "checked_in"
            appt.token_number = visit.token_number
            appt.save(update_fields=["status", "token_number", "updated_at"])
        return visit
