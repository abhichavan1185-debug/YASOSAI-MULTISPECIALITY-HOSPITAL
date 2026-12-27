"""Role definitions shared by permissions across the whole platform."""


class Role:
    SUPER_ADMIN = "super_admin"
    HOSPITAL_ADMIN = "hospital_admin"
    RECEPTIONIST = "receptionist"
    DOCTOR = "doctor"
    NURSE = "nurse"
    PHARMACIST = "pharmacist"
    LAB_TECHNICIAN = "lab_technician"
    BILLING_EXECUTIVE = "billing_executive"
    ACCOUNTANT = "accountant"
    INVENTORY_MANAGER = "inventory_manager"
    HR_MANAGER = "hr_manager"
    PATIENT = "patient"

    CHOICES = [
        (SUPER_ADMIN, "Super Administrator"),
        (HOSPITAL_ADMIN, "Hospital Administrator"),
        (RECEPTIONIST, "Receptionist"),
        (DOCTOR, "Doctor"),
        (NURSE, "Nurse"),
        (PHARMACIST, "Pharmacist"),
        (LAB_TECHNICIAN, "Laboratory Technician"),
        (BILLING_EXECUTIVE, "Billing Executive"),
        (ACCOUNTANT, "Accountant"),
        (INVENTORY_MANAGER, "Inventory Manager"),
        (HR_MANAGER, "HR Manager"),
        (PATIENT, "Patient"),
    ]

    ADMINS = (SUPER_ADMIN, HOSPITAL_ADMIN)
    STAFF = (
        SUPER_ADMIN, HOSPITAL_ADMIN, RECEPTIONIST, DOCTOR, NURSE, PHARMACIST,
        LAB_TECHNICIAN, BILLING_EXECUTIVE, ACCOUNTANT, INVENTORY_MANAGER, HR_MANAGER,
    )
    ALL = STAFF + (PATIENT,)
    CLINICAL = (DOCTOR, NURSE)
    FINANCE = (BILLING_EXECUTIVE, ACCOUNTANT)
