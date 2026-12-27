from django.contrib import admin

from . import models


class OTRoomAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'name', 'floor', 'status', 'equipment_notes')
    search_fields = ('code', 'name', 'floor')
    list_filter = ('status',)


class SurgeryAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'admission', 'procedure_name', 'ot_room', 'surgeon')
    search_fields = ('procedure_name',)
    list_filter = ('status', 'priority')


class PreOpChecklistAdmin(admin.ModelAdmin):
    list_display = ('id', 'surgery', 'consent_signed', 'fasting_confirmed', 'site_marked', 'allergies_checked')
    search_fields = ('notes',)
    list_filter = ('consent_signed', 'fasting_confirmed', 'site_marked')


class PostOpNoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'surgery', 'written_by')


admin.site.register(models.OTRoom, OTRoomAdmin)
admin.site.register(models.Surgery, SurgeryAdmin)
admin.site.register(models.PreOpChecklist, PreOpChecklistAdmin)
admin.site.register(models.PostOpNote, PostOpNoteAdmin)
