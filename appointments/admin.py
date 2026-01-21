from django.contrib import admin
from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = [
        'booking_id', 'patient_name', 'doctor', 'appointment_date',
        'time_slot_start', 'status', 'booking_method', 'created_at'
    ]
    list_filter = ['status', 'booking_method', 'appointment_date', 'doctor']
    search_fields = [
        'booking_id', 'patient_name', 'patient_phone', 'patient_email',
        'doctor__user__first_name', 'doctor__user__last_name'
    ]
    readonly_fields = ['booking_id', 'created_at', 'updated_at']
    date_hierarchy = 'appointment_date'
    ordering = ['-created_at']
    
    fieldsets = (
        ('Booking Info', {
            'fields': ('booking_id', 'doctor', 'status', 'booking_method')
        }),
        ('Patient Information', {
            'fields': ('patient_user', 'patient_name', 'patient_phone', 'patient_email', 'patient_age', 'patient_gender')
        }),
        ('Appointment Details', {
            'fields': ('appointment_date', 'time_slot_start', 'time_slot_end', 'symptoms', 'notes')
        }),
        ('Admin', {
            'fields': ('admin_notes', 'attachment', 'created_at', 'updated_at')
        }),
    )
    
    actions = ['approve_appointments', 'reject_appointments', 'mark_completed']
    
    def approve_appointments(self, request, queryset):
        queryset.update(status='approved')
        self.message_user(request, f"{queryset.count()} appointments approved.")
    approve_appointments.short_description = "Approve selected appointments"
    
    def reject_appointments(self, request, queryset):
        queryset.update(status='rejected')
        self.message_user(request, f"{queryset.count()} appointments rejected.")
    reject_appointments.short_description = "Reject selected appointments"
    
    def mark_completed(self, request, queryset):
        queryset.update(status='completed')
        self.message_user(request, f"{queryset.count()} appointments marked as completed.")
    mark_completed.short_description = "Mark as completed"
