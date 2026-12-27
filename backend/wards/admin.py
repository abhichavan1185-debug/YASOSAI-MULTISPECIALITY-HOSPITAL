from django.contrib import admin

from . import models


class WardAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'name', 'ward_type', 'floor', 'department')
    search_fields = ('code', 'name', 'floor')
    list_filter = ('ward_type', 'is_active')


class BedAdmin(admin.ModelAdmin):
    list_display = ('id', 'ward', 'bed_number', 'status', 'daily_charge', 'nursing_charge_per_day')
    search_fields = ('bed_number', 'notes')
    list_filter = ('status',)


admin.site.register(models.Ward, WardAdmin)
admin.site.register(models.Bed, BedAdmin)
