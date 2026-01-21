from django import forms
from .models import Appointment
from doctors.models import Doctor


class AppointmentBookingForm(forms.ModelForm):
    """Form for patients to book appointments"""
    class Meta:
        model = Appointment
        fields = [
            'patient_name', 'patient_phone', 'patient_email',
            'patient_age', 'patient_gender', 'symptoms', 'attachment'
        ]
        widgets = {
            'symptoms': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Describe your symptoms briefly...'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name != 'attachment':
                field.widget.attrs['class'] = 'form-control'
            else:
                field.widget.attrs['class'] = 'form-control-file'
        
        self.fields['patient_name'].widget.attrs['placeholder'] = 'Full Name'
        self.fields['patient_phone'].widget.attrs['placeholder'] = 'Phone Number'
        self.fields['patient_email'].widget.attrs['placeholder'] = 'Email Address'
        self.fields['patient_age'].widget.attrs['placeholder'] = 'Age'


class AppointmentStatusForm(forms.ModelForm):
    """Form for admin to update appointment status"""
    class Meta:
        model = Appointment
        fields = ['status', 'admin_notes']
        widgets = {
            'admin_notes': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'


class RescheduleForm(forms.Form):
    """Form to reschedule an appointment"""
    new_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}))
    new_time_start = forms.TimeField(widget=forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}))
    new_time_end = forms.TimeField(widget=forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}))
    reason = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        required=False
    )
