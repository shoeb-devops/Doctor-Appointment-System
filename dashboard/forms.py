from django import forms
from accounts.models import User
from accounts.forms import CustomUserCreationForm
from doctors.models import Doctor

class AddUserForm(CustomUserCreationForm):
    role = forms.ChoiceField(choices=User.ROLE_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))
    
    class Meta(CustomUserCreationForm.Meta):
        fields = CustomUserCreationForm.Meta.fields + ['role', 'profile_picture']

class AddDoctorUserForm(CustomUserCreationForm):
    role = forms.CharField(initial='doctor', widget=forms.HiddenInput())
    
    class Meta(CustomUserCreationForm.Meta):
        fields = CustomUserCreationForm.Meta.fields + ['profile_picture']

class EditDoctorUserForm(forms.ModelForm):
    """Form for editing doctor user details (excluding password)"""
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'phone', 'profile_picture']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'

class AddDoctorProfileForm(forms.ModelForm):
    SPECIALIZATION_CHOICES = [
        ('General Medicine', 'General Medicine'),
        ('Cardiology', 'Cardiology'),
        ('Dermatology', 'Dermatology'),
        ('Pediatrics', 'Pediatrics'),
        ('Orthopedics', 'Orthopedics'),
        ('Gynecology', 'Gynecology'),
        ('Neurology', 'Neurology'),
        ('Psychiatry', 'Psychiatry'),
        ('Dentists', 'Dentists'),
        ('ENT', 'ENT'),
        ('Ophthalmology', 'Ophthalmology'),
        ('Urology', 'Urology'),
        ('Gastroenterology', 'Gastroenterology'),
        ('Physical Therapy', 'Physical Therapy'),
        ('Surgery', 'Surgery'),
        ('Other', 'Other'),
    ]

    specialization = forms.ChoiceField(
        choices=SPECIALIZATION_CHOICES, 
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Doctor
        fields = ['specialization', 'qualifications', 'bio', 'consultation_fee', 
                  'experience_years', 'hospital_affiliation', 'is_active']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
            'qualifications': forms.Textarea(attrs={'rows': 2}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name != 'is_active':
                field.widget.attrs['class'] = 'form-control'
            else:
                field.widget.attrs['class'] = 'form-check-input'
