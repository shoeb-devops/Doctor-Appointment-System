from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.forms import modelformset_factory
from datetime import datetime, timedelta, date
from .models import Doctor, ChamberSchedule, DayOff
from .forms import DoctorProfileForm, ChamberScheduleForm, DayOffForm
from appointments.models import Appointment


def doctor_list(request):
    """Public list of all active doctors"""
    doctors = Doctor.objects.filter(is_active=True).select_related('user')
    specializations = Doctor.objects.filter(is_active=True).values_list('specialization', flat=True).distinct()
    
    # Filter by specialization
    spec_filter = request.GET.get('specialization')
    if spec_filter:
        doctors = doctors.filter(specialization=spec_filter)
    
    context = {
        'doctors': doctors,
        'specializations': specializations,
        'selected_spec': spec_filter,
    }
    return render(request, 'doctors/doctor_list.html', context)


def doctor_profile(request, slug):
    """Public doctor profile with shareable URL"""
    doctor = get_object_or_404(Doctor, profile_slug=slug, is_active=True)
    schedules = doctor.schedules.filter(is_active=True).order_by('day_of_week')
    
    # Get available dates for next 30 days
    available_dates = get_available_dates(doctor, days=30)
    
    context = {
        'doctor': doctor,
        'schedules': schedules,
        'available_dates': available_dates,
    }
    return render(request, 'doctors/doctor_profile.html', context)


def get_available_dates(doctor, days=30):
    """Get list of available dates for booking"""
    available = []
    today = date.today()
    
    # Get doctor's schedule days
    schedule_days = list(doctor.schedules.filter(is_active=True).values_list('day_of_week', flat=True))
    
    # Get day-offs
    day_offs = list(doctor.days_off.filter(date__gte=today).values_list('date', flat=True))
    
    for i in range(days):
        check_date = today + timedelta(days=i)
        weekday = check_date.weekday()
        
        if weekday in schedule_days and check_date not in day_offs:
            available.append({
                'date': check_date,
                'weekday': check_date.strftime('%A'),
                'formatted': check_date.strftime('%B %d, %Y'),
            })
    
    return available


@require_GET
def get_available_slots(request, slug):
    """API endpoint to get available time slots for a specific date"""
    doctor = get_object_or_404(Doctor, profile_slug=slug, is_active=True)
    date_str = request.GET.get('date')
    
    if not date_str:
        return JsonResponse({'error': 'Date is required'}, status=400)
    
    try:
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'error': 'Invalid date format'}, status=400)
    
    # Check if it's a day off
    if doctor.days_off.filter(date=selected_date).exists():
        return JsonResponse({'slots': [], 'message': 'Doctor is not available on this date'})
    
    # Get schedule for this weekday
    weekday = selected_date.weekday()
    try:
        schedule = doctor.schedules.get(day_of_week=weekday, is_active=True)
    except ChamberSchedule.DoesNotExist:
        return JsonResponse({'slots': [], 'message': 'No schedule for this day'})
    
    # Get all time slots
    all_slots = schedule.get_time_slots()
    
    # Get booked slots for this date
    booked_appointments = Appointment.objects.filter(
        doctor=doctor,
        appointment_date=selected_date,
        status__in=['pending', 'approved']
    ).values_list('time_slot_start', flat=True)
    
    booked_times = [t.strftime('%H:%M:%S') for t in booked_appointments]
    
    # Filter available slots
    available_slots = []
    for slot in all_slots:
        slot_time = slot['start'].strftime('%H:%M:%S')
        if slot_time not in booked_times:
            # Skip past times for today
            if selected_date == date.today():
                if slot['start'] <= datetime.now().time():
                    continue
            available_slots.append({
                'start': slot['start'].strftime('%H:%M'),
                'end': slot['end'].strftime('%H:%M'),
                'display': slot['display'],
            })
    
    return JsonResponse({
        'slots': available_slots,
        'date': selected_date.strftime('%B %d, %Y'),
        'doctor': doctor.user.get_full_name(),
    })


@login_required
def manage_schedule(request):
    """Doctor or admin can manage chamber schedule"""
    if not (request.user.is_doctor or request.user.is_doctor_manager):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard:home')
    
    if request.user.is_doctor:
        try:
            doctor = request.user.doctor_profile
        except Doctor.DoesNotExist:
            messages.error(request, 'Doctor profile not found.')
            return redirect('dashboard:home')
    else:
        # For managers, allow selecting a doctor
        doctor_id = request.GET.get('doctor_id')
        if doctor_id:
            doctor = get_object_or_404(Doctor, id=doctor_id)
        else:
            doctors = Doctor.objects.filter(is_active=True)
            return render(request, 'doctors/select_doctor.html', {'doctors': doctors})
    
    # Ensure schedules exist for all 7 days
    existing_days = set(doctor.schedules.values_list('day_of_week', flat=True))
    for day_code, day_name in ChamberSchedule.DAY_CHOICES:
        if day_code not in existing_days:
            ChamberSchedule.objects.create(
                doctor=doctor,
                day_of_week=day_code,
                start_time='09:00',
                end_time='17:00',
                is_active=False
            )
    
    ScheduleFormSet = modelformset_factory(
        ChamberSchedule, 
        form=ChamberScheduleForm, 
        extra=0,
        can_delete=False
    )
    
    if request.method == 'POST':
        formset = ScheduleFormSet(request.POST, queryset=doctor.schedules.all().order_by('day_of_week'))
        if formset.is_valid():
            formset.save()
            messages.success(request, 'Weekly schedule updated successfully!')
            return redirect('doctors:manage_schedule')
    else:
        formset = ScheduleFormSet(queryset=doctor.schedules.all().order_by('day_of_week'))
    
    context = {
        'doctor': doctor,
        'formset': formset,
    }
    return render(request, 'doctors/manage_schedule.html', context)


@login_required
def manage_dayoffs(request):
    """Manage day-offs for doctors"""
    if not (request.user.is_doctor or request.user.is_doctor_manager):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard:home')
    
    if request.user.is_doctor:
        try:
            doctor = request.user.doctor_profile
        except Doctor.DoesNotExist:
            messages.error(request, 'Doctor profile not found.')
            return redirect('dashboard:home')
    else:
        doctor_id = request.GET.get('doctor_id')
        if doctor_id:
            doctor = get_object_or_404(Doctor, id=doctor_id)
        else:
            doctors = Doctor.objects.filter(is_active=True)
            return render(request, 'doctors/select_doctor.html', {'doctors': doctors})
    
    if request.method == 'POST':
        form = DayOffForm(request.POST)
        if form.is_valid():
            day_off = form.save(commit=False)
            day_off.doctor = doctor
            day_off.save()
            messages.success(request, f'Day off added for {day_off.date}')
            return redirect('doctors:manage_dayoffs')
    else:
        form = DayOffForm()
    
    upcoming_dayoffs = doctor.days_off.filter(date__gte=date.today())
    
    context = {
        'doctor': doctor,
        'form': form,
        'dayoffs': upcoming_dayoffs,
    }
    return render(request, 'doctors/manage_dayoffs.html', context)


@login_required
def delete_dayoff(request, pk):
    """Delete a day-off"""
    day_off = get_object_or_404(DayOff, pk=pk)
    
    # Check permission
    if request.user.is_doctor:
        if not hasattr(request.user, 'doctor_profile') or day_off.doctor != request.user.doctor_profile:
            messages.error(request, 'Permission denied.')
            return redirect('dashboard:home')
    elif not request.user.is_doctor_manager:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    day_off.delete()
    messages.success(request, 'Day off removed.')
    return redirect('doctors:manage_dayoffs')
