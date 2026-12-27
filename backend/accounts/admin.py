from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AuditLog, User


class HospitalUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Hospital", {"fields": ("role", "phone", "must_change_password")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Hospital", {"fields": ("email", "role", "phone")}),)
    list_display = ("username", "email", "role", "is_active")
    list_filter = ("role", "is_active")


class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "action", "entity", "entity_id")
    list_filter = ("action", "entity")
    search_fields = ("entity", "entity_id", "user__username")
    readonly_fields = [f.name for f in AuditLog._meta.fields]


admin.site.register(User, HospitalUserAdmin)
admin.site.register(AuditLog, AuditLogAdmin)
