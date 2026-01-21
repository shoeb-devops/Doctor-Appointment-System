from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.urls import reverse
import uuid


class Doctor(models.Model):
    """Doctor profile with specialization and bio"""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='doctor_profile'
    )
    specialization = models.CharField(max_length=100)
    qualifications = models.TextField(help_text="Degrees, certifications, etc.")
    bio = models.TextField(blank=True)
    profile_slug = models.SlugField(max_length=100, unique=True, blank=True)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    experience_years = models.PositiveIntegerField(default=0)
    hospital_affiliation = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Dr. {self.user.get_full_name()} - {self.specialization}"
    
    def save(self, *args, **kwargs):
        if not self.profile_slug:
            base_slug = slugify(f"dr-{self.user.get_full_name()}")
            unique_slug = base_slug
            counter = 1
            while Doctor.objects.filter(profile_slug=unique_slug).exists():
                unique_slug = f"{base_slug}-{counter}"
                counter += 1
            self.profile_slug = unique_slug
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('doctors:profile', kwargs={'slug': self.profile_slug})
    
    def get_shareable_url(self):
        return self.get_absolute_url()


class ChamberSchedule(models.Model):
    """Weekly chamber schedule for doctors"""
    DAY_CHOICES = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]
    
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name='schedules'
    )
    day_of_week = models.IntegerField(choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration = models.PositiveIntegerField(
        default=30,
        help_text="Duration of each slot in minutes"
    )
    max_patients = models.PositiveIntegerField(
        default=20,
        help_text="Maximum patients per day"
    )
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['doctor', 'day_of_week']
        ordering = ['day_of_week', 'start_time']
    
    def __str__(self):
        return f"{self.doctor.user.get_full_name()} - {self.get_day_of_week_display()}"
    
    def get_time_slots(self):
        """Generate time slots based on schedule"""
        from datetime import datetime, timedelta
        slots = []
        current = datetime.combine(datetime.today(), self.start_time)
        end = datetime.combine(datetime.today(), self.end_time)
        
        while current + timedelta(minutes=self.slot_duration) <= end:
            slot_end = current + timedelta(minutes=self.slot_duration)
            slots.append({
                'start': current.time(),
                'end': slot_end.time(),
                'display': f"{current.strftime('%I:%M %p')} - {slot_end.strftime('%I:%M %p')}"
            })
            current = slot_end
        
        return slots


class DayOff(models.Model):
    """Custom day-off for doctors"""
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name='days_off'
    )
    date = models.DateField()
    reason = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['doctor', 'date']
        ordering = ['date']
    
    def __str__(self):
        return f"{self.doctor.user.get_full_name()} - {self.date}"
