from django.contrib import admin
from .models import Doctor, ChamberSchedule, DayOff


class ChamberScheduleInline(admin.TabularInline):
    model = ChamberSchedule
    extra = 1


class DayOffInline(admin.TabularInline):
    model = DayOff
    extra = 0


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ['user', 'specialization', 'consultation_fee', 'experience_years', 'is_active']
    list_filter = ['specialization', 'is_active']
    search_fields = ['user__first_name', 'user__last_name', 'specialization']
    prepopulated_fields = {'profile_slug': ('user',)}
    inlines = [ChamberScheduleInline, DayOffInline]


@admin.register(ChamberSchedule)
class ChamberScheduleAdmin(admin.ModelAdmin):
    list_display = ['doctor', 'day_of_week', 'start_time', 'end_time', 'slot_duration', 'is_active']
    list_filter = ['day_of_week', 'is_active']
    search_fields = ['doctor__user__first_name', 'doctor__user__last_name']


@admin.register(DayOff)
class DayOffAdmin(admin.ModelAdmin):
    list_display = ['doctor', 'date', 'reason']
    list_filter = ['date']
    search_fields = ['doctor__user__first_name', 'doctor__user__last_name', 'reason']
