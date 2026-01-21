from django.db import models
from django.conf import settings
from doctors.models import Doctor
import uuid


class Appointment(models.Model):
    """Appointment booking model"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rescheduled', 'Rescheduled'),
    ]
    
    BOOKING_METHOD_CHOICES = [
        ('web', 'Website'),
        ('whatsapp', 'WhatsApp'),
        ('phone', 'Phone'),
    ]
    
    booking_id = models.CharField(max_length=20, unique=True, blank=True)
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name='appointments'
    )
    # Patient info (can be guest or registered user)
    patient_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments'
    )
    patient_name = models.CharField(max_length=100)
    patient_phone = models.CharField(max_length=20)
    patient_email = models.EmailField(blank=True)
    patient_age = models.PositiveIntegerField(null=True, blank=True)
    patient_gender = models.CharField(
        max_length=10,
        choices=[('male', 'Male'), ('female', 'Female'), ('other', 'Other')],
        blank=True
    )
    
    # Appointment details
    appointment_date = models.DateField()
    time_slot_start = models.TimeField()
    time_slot_end = models.TimeField()
    
    # Status and notes
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    symptoms = models.TextField(blank=True, help_text="Brief description of symptoms")
    notes = models.TextField(blank=True, help_text="Additional notes")
    admin_notes = models.TextField(blank=True, help_text="Internal notes for admin")
    
    # Booking method
    booking_method = models.CharField(
        max_length=20,
        choices=BOOKING_METHOD_CHOICES,
        default='web'
    )
    
    # File attachment (for WhatsApp booking)
    attachment = models.FileField(upload_to='appointments/attachments/', blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-appointment_date', 'time_slot_start']
        unique_together = ['doctor', 'appointment_date', 'time_slot_start']
    
    def __str__(self):
        return f"{self.booking_id} - {self.patient_name} with Dr. {self.doctor.user.get_full_name()}"
    
    def save(self, *args, **kwargs):
        if not self.booking_id:
            self.booking_id = f"APT-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)
    
    @property
    def time_slot_display(self):
        return f"{self.time_slot_start.strftime('%I:%M %p')} - {self.time_slot_end.strftime('%I:%M %p')}"
    
    def get_whatsapp_message(self):
        """Generate WhatsApp message for booking confirmation"""
        message = f"""🏥 *Appointment Booking Request*

📋 *Booking ID:* {self.booking_id}
👨‍⚕️ *Doctor:* Dr. {self.doctor.user.get_full_name()}
🏷️ *Specialization:* {self.doctor.specialization}

👤 *Patient Name:* {self.patient_name}
📞 *Phone:* {self.patient_phone}
📅 *Date:* {self.appointment_date.strftime('%B %d, %Y')}
⏰ *Time:* {self.time_slot_display}

📝 *Symptoms:* {self.symptoms or 'Not specified'}

Status: {self.get_status_display()}
"""
        return message
