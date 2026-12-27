from django.contrib import admin

from . import models


class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'name', 'head', 'phone', 'location')
    search_fields = ('code', 'name', 'phone')
    list_filter = ('is_clinical', 'is_active')


admin.site.register(models.Department, DepartmentAdmin)
