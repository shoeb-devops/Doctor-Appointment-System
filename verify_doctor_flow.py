import os
import django
from django.test import Client
from django.urls import reverse

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'doctor_appointment.settings')
django.setup()

from accounts.models import User
from doctors.models import Doctor

def verify_doctor_creation():
    print("Starting verification of Add Doctor flow...")
    
    # 1. Setup Admin Client
    admin_user, created = User.objects.get_or_create(username='test_admin', email='admin@test.com')
    if created:
        admin_user.set_password('admin123')
        admin_user.role = 'admin'
        admin_user.is_superuser = True
        admin_user.is_staff = True
        admin_user.save()
    
    client = Client()
    client.force_login(admin_user)
    print("Logged in as admin.")
    
    # 2. Prepare Data (Simulating the form without username)
    # Note: 'role' is hidden in form, so we must send it.
    post_data = {
        'first_name': 'Test',
        'last_name': 'Doctor',
        'email': 'testdoctor@example.com',
        'phone': '01700000000',
        'role': 'doctor',  # Hidden field
        'password1': 'TestPass123',
        'password2': 'TestPass123',
        
        # Profile fields
        'specialization': 'Cardiology',
        'consultation_fee': 1000,
        'experience_years': 5,
        'hospital_affiliation': 'Test Hospital',
        'qualifications': 'MBBS',
        'bio': 'Test Bio',
        'is_active': 'on'
    }
    
    # 3. Send POST request
    url = reverse('dashboard:add_doctor')
    print(f"Sending POST to {url}...")
    
    try:
        response = client.post(url, post_data)
        
        if response.status_code == 302:
            print("SUCCESS: Redirected (302) as expected.")
            print(f"Redirect Location: {response.url}")
            
            if 'manage_schedule' in response.url:
                print("SUCCESS: Redirected to Manage Schedule page.")
            else:
                print("WARNING: Redirected but NOT to schedule page.")
                
            # 4. Verify Database
            if User.objects.filter(email='testdoctor@example.com').exists():
                new_user = User.objects.get(email='testdoctor@example.com')
                print(f"SUCCESS: User created. Username: {new_user.username}")
                
                if Doctor.objects.filter(user=new_user).exists():
                    print("SUCCESS: Doctor profile created.")
                else:
                    print("FAILURE: Doctor profile NOT created.")
            else:
                print("FAILURE: User NOT created in database.")
                
        else:
            print(f"FAILURE: Expected 302 Redirect, got {response.status_code}")
            if hasattr(response, 'context') and response.context.get('user_form'):
                print("Form Errors (User):", response.context['user_form'].errors)
            if hasattr(response, 'context') and response.context.get('profile_form'):
                print("Form Errors (Profile):", response.context['profile_form'].errors)
                
    except Exception as e:
        print(f"EXCEPTION: {str(e)}")

    # Cleanup
    try:
        User.objects.filter(email='testdoctor@example.com').delete()
        print("Cleanup complete.")
    except:
        pass

if __name__ == '__main__':
    verify_doctor_creation()
