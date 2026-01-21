from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.urls import reverse
from datetime import datetime
from urllib.parse import quote
from .models import Appointment
from .forms import AppointmentBookingForm, AppointmentStatusForm, RescheduleForm
from doctors.models import Doctor


def book_appointment(request, slug):
    """Book an appointment with a doctor"""
    doctor = get_object_or_404(Doctor, profile_slug=slug, is_active=True)
    
    if request.method == 'POST':
        form = AppointmentBookingForm(request.POST, request.FILES)
        date_str = request.POST.get('appointment_date')
        time_start_str = request.POST.get('time_slot_start')
        time_end_str = request.POST.get('time_slot_end')
        
        if form.is_valid() and date_str and time_start_str:
            try:
                appointment_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                time_start = datetime.strptime(time_start_str, '%H:%M').time()
                time_end = datetime.strptime(time_end_str, '%H:%M').time() if time_end_str else None
                
                # Check if slot is still available
                if Appointment.objects.filter(
                    doctor=doctor,
                    appointment_date=appointment_date,
                    time_slot_start=time_start,
                    status__in=['pending', 'approved']
                ).exists():
                    messages.error(request, 'This slot is no longer available. Please select another.')
                    return redirect('appointments:book', slug=slug)
                
                appointment = form.save(commit=False)
                appointment.doctor = doctor
                appointment.appointment_date = appointment_date
                appointment.time_slot_start = time_start
                appointment.time_slot_end = time_end or time_start
                
                if request.user.is_authenticated:
                    appointment.patient_user = request.user
                
                appointment.save()
                
                messages.success(request, f'Appointment booked successfully! Your booking ID is {appointment.booking_id}')
                return redirect('appointments:confirmation', booking_id=appointment.booking_id)
                
            except ValueError as e:
                messages.error(request, 'Invalid date or time format.')
    else:
        form = AppointmentBookingForm()
        if request.user.is_authenticated:
            form.initial = {
                'patient_name': request.user.get_full_name(),
                'patient_phone': request.user.phone,
                'patient_email': request.user.email,
            }
    
    context = {
        'doctor': doctor,
        'form': form,
    }
    return render(request, 'appointments/book_appointment.html', context)


def appointment_confirmation(request, booking_id):
    """Show appointment confirmation page"""
    appointment = get_object_or_404(Appointment, booking_id=booking_id)
    
    # Generate WhatsApp link
    whatsapp_message = appointment.get_whatsapp_message()
    whatsapp_url = f"https://wa.me/8801670270120?text={quote(whatsapp_message)}"
    
    context = {
        'appointment': appointment,
        'whatsapp_url': whatsapp_url,
    }
    return render(request, 'appointments/confirmation.html', context)


def book_via_whatsapp(request, slug):
    """Generate WhatsApp booking link with prefilled message"""
    doctor = get_object_or_404(Doctor, profile_slug=slug, is_active=True)
    
    if request.method == 'POST':
        form = AppointmentBookingForm(request.POST, request.FILES)
        date_str = request.POST.get('appointment_date')
        time_str = request.POST.get('time_slot')
        
        if form.is_valid():
            patient_name = form.cleaned_data['patient_name']
            patient_phone = form.cleaned_data['patient_phone']
            symptoms = form.cleaned_data.get('symptoms', '')
            
            # Create prefilled WhatsApp message
            message = f"""🏥 *Appointment Booking Request*

👨‍⚕️ *Doctor:* Dr. {doctor.user.get_full_name()}
🏷️ *Specialization:* {doctor.specialization}

👤 *Patient Name:* {patient_name}
📞 *Phone:* {patient_phone}
📅 *Preferred Date:* {date_str or 'To be confirmed'}
⏰ *Preferred Time:* {time_str or 'To be confirmed'}

📝 *Symptoms:* {symptoms or 'Not specified'}

Please confirm my appointment. Thank you!
"""
            
            # Save as WhatsApp booking
            appointment = form.save(commit=False)
            appointment.doctor = doctor
            appointment.booking_method = 'whatsapp'
            if date_str:
                try:
                    appointment.appointment_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                except:
                    appointment.appointment_date = datetime.today().date()
            else:
                appointment.appointment_date = datetime.today().date()
            
            appointment.time_slot_start = datetime.now().time()
            appointment.time_slot_end = datetime.now().time()
            appointment.save()
            
            whatsapp_url = f"https://wa.me/8801670270120?text={quote(message)}"
            return redirect(whatsapp_url)
    
    form = AppointmentBookingForm()
    context = {
        'doctor': doctor,
        'form': form,
        'via_whatsapp': True,
    }
    return render(request, 'appointments/book_appointment.html', context)


def check_booking_status(request):
    """Check appointment status by booking ID"""
    booking_id = request.GET.get('booking_id', '').strip()
    
    if request.method == 'POST' or booking_id:
        if request.method == 'POST':
            booking_id = request.POST.get('booking_id', '').strip()
        
        if booking_id:
            try:
                appointment = Appointment.objects.get(booking_id=booking_id)
                return render(request, 'appointments/status.html', {'appointment': appointment})
            except Appointment.DoesNotExist:
                messages.error(request, 'No appointment found with this booking ID.')
    
    return render(request, 'appointments/check_status.html')


@login_required
def my_appointments(request):
    """Show logged-in patient's appointments"""
    appointments = Appointment.objects.filter(patient_user=request.user).order_by('-appointment_date')
    return render(request, 'appointments/my_appointments.html', {'appointments': appointments})


@login_required
def cancel_appointment(request, booking_id):
    """Cancel an appointment"""
    appointment = get_object_or_404(Appointment, booking_id=booking_id)
    
    # Check permission
    if appointment.patient_user != request.user and not request.user.is_doctor_manager:
        messages.error(request, 'Permission denied.')
        return redirect('appointments:my_appointments')
    
    if appointment.status in ['pending', 'approved']:
        appointment.status = 'cancelled'
        appointment.save()
        messages.success(request, 'Appointment cancelled successfully.')
    else:
        messages.error(request, 'This appointment cannot be cancelled.')
    
    return redirect('appointments:my_appointments')
