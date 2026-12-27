from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class EmployeeProfile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="employee_profile")
    employee_code = models.CharField(max_length=30, unique=True)
    department = models.ForeignKey("departments.Department", null=True, blank=True, on_delete=models.SET_NULL, related_name="employees")
    designation = models.CharField(max_length=100)
    joining_date = models.DateField()
    base_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    address = models.CharField(max_length=255, blank=True)
    emergency_contact = models.CharField(max_length=120, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["employee_code"]

    def __str__(self):
        return f"{self.employee_code} {self.user}"


class Shift(TimeStampedModel):
    name = models.CharField(max_length=60, unique=True)
    start_time = models.TimeField()
    end_time = models.TimeField()

    def __str__(self):
        return f"{self.name} ({self.start_time:%H:%M}-{self.end_time:%H:%M})"


class ShiftAssignment(TimeStampedModel):
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name="shift_assignments")
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="assignments")
    date = models.DateField()
    ward = models.ForeignKey("wards.Ward", null=True, blank=True, on_delete=models.SET_NULL, related_name="shift_assignments")

    class Meta:
        ordering = ["-date"]
        constraints = [models.UniqueConstraint(fields=["employee", "shift", "date"], name="uniq_shift_assignment")]

    def __str__(self):
        return f"{self.employee} {self.shift.name} {self.date}"


class Attendance(TimeStampedModel):
    STATUS = [("present", "Present"), ("absent", "Absent"), ("half_day", "Half day"), ("leave", "On leave"), ("holiday", "Holiday")]
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name="attendance")
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS, default="present")
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    notes = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-date"]
        verbose_name_plural = "attendance"
        constraints = [models.UniqueConstraint(fields=["employee", "date"], name="uniq_attendance_day")]

    def __str__(self):
        return f"{self.employee.employee_code} {self.date} {self.status}"


class LeaveRequest(TimeStampedModel):
    TYPES = [("casual", "Casual"), ("sick", "Sick"), ("earned", "Earned"), ("maternity", "Maternity"), ("unpaid", "Unpaid")]
    STATUS = [("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")]
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name="leave_requests")
    leave_type = models.CharField(max_length=10, choices=TYPES)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.employee.employee_code} {self.leave_type} {self.start_date}"


class SalaryRecord(TimeStampedModel):
    STATUS = [("draft", "Draft"), ("approved", "Approved"), ("paid", "Paid")]
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT, related_name="salary_records")
    month = models.PositiveSmallIntegerField()
    year = models.PositiveSmallIntegerField()
    basic = models.DecimalField(max_digits=12, decimal_places=2)
    allowances = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_pay = models.DecimalField(max_digits=12, decimal_places=2, editable=False, default=0)
    status = models.CharField(max_length=10, choices=STATUS, default="draft")
    paid_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-year", "-month"]
        constraints = [models.UniqueConstraint(fields=["employee", "month", "year"], name="uniq_salary_period"),
                       models.CheckConstraint(condition=models.Q(month__gte=1, month__lte=12), name="salary_month_valid")]

    def save(self, *args, **kwargs):
        self.net_pay = self.basic + self.allowances - self.deductions
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee.employee_code} {self.month}/{self.year}"
