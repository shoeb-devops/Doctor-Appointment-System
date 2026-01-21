from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count, Q
from django.core.paginator import Paginator
from datetime import date, timedelta
from appointments.models import Appointment
from appointments.forms import AppointmentStatusForm, RescheduleForm
from doctors.models import Doctor, ChamberSchedule, DayOff
from accounts.models import User


def role_required(*roles):
    """Decorator to check user role"""
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.role not in roles and not request.user.is_superuser:
                messages.error(request, 'You do not have permission to access this page.')
                return redirect('home')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


@login_required
def dashboard_home(request):
    """Main dashboard home - role-based view"""
    context = {'user': request.user}
    
    if request.user.is_admin_user or request.user.is_doctor_manager:
        # Admin/Manager dashboard
        today = date.today()
        context.update({
            'total_doctors': Doctor.objects.filter(is_active=True).count(),
            'total_appointments': Appointment.objects.count(),
            'pending_appointments': Appointment.objects.filter(status='pending').count(),
            'today_appointments': Appointment.objects.filter(appointment_date=today).count(),
            'recent_appointments': Appointment.objects.order_by('-created_at')[:10],
            'upcoming_appointments': Appointment.objects.filter(
                appointment_date__gte=today,
                status='approved'
            ).order_by('appointment_date', 'time_slot_start')[:10],
        })
        return render(request, 'dashboard/admin_dashboard.html', context)
    
    elif request.user.is_doctor:
        # Doctor dashboard
        try:
            doctor = request.user.doctor_profile
            today = date.today()
            context.update({
                'doctor': doctor,
                'today_appointments': Appointment.objects.filter(
                    doctor=doctor, 
                    appointment_date=today
                ).order_by('time_slot_start'),
                'pending_count': Appointment.objects.filter(doctor=doctor, status='pending').count(),
                'upcoming_appointments': Appointment.objects.filter(
                    doctor=doctor,
                    appointment_date__gte=today,
                    status='approved'
                ).order_by('appointment_date', 'time_slot_start')[:10],
            })
            return render(request, 'dashboard/doctor_dashboard.html', context)
        except Doctor.DoesNotExist:
            messages.warning(request, 'Doctor profile not found. Please contact admin.')
            return render(request, 'dashboard/patient_dashboard.html', context)
    
    else:
        # Patient dashboard
        context.update({
            'my_appointments': Appointment.objects.filter(
                patient_user=request.user
            ).order_by('-appointment_date')[:10],
        })
        return render(request, 'dashboard/patient_dashboard.html', context)


@login_required
def booking_requests(request):
    """View all booking requests (admin/manager only)"""
    if not (request.user.is_admin_user or request.user.is_doctor_manager):
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    status_filter = request.GET.get('status', 'all')
    doctor_filter = request.GET.get('doctor', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    appointments = Appointment.objects.all().order_by('-created_at')
    
    if status_filter != 'all':
        appointments = appointments.filter(status=status_filter)
    
    if doctor_filter:
        appointments = appointments.filter(doctor_id=doctor_filter)
    
    if date_from:
        appointments = appointments.filter(appointment_date__gte=date_from)
    
    if date_to:
        appointments = appointments.filter(appointment_date__lte=date_to)
    
    paginator = Paginator(appointments, 20)
    page = request.GET.get('page', 1)
    appointments = paginator.get_page(page)
    
    context = {
        'appointments': appointments,
        'doctors': Doctor.objects.filter(is_active=True),
        'status_choices': Appointment.STATUS_CHOICES,
        'status_filter': status_filter,
        'doctor_filter': doctor_filter,
        'date_from': date_from,
        'date_to': date_to,
    }
    return render(request, 'dashboard/booking_requests.html', context)


@login_required
def appointment_detail(request, booking_id):
    """View and manage a single appointment"""
    appointment = get_object_or_404(Appointment, booking_id=booking_id)
    
    # Check permission
    can_manage = request.user.is_admin_user or request.user.is_doctor_manager
    if request.user.is_doctor:
        try:
            if appointment.doctor == request.user.doctor_profile:
                can_manage = True
        except:
            pass
    
    if not can_manage and appointment.patient_user != request.user:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    if request.method == 'POST' and can_manage:
        action = request.POST.get('action')
        
        if action == 'approve':
            appointment.status = 'approved'
            appointment.save()
            messages.success(request, 'Appointment approved!')
        
        elif action == 'reject':
            appointment.status = 'rejected'
            appointment.admin_notes = request.POST.get('admin_notes', '')
            appointment.save()
            messages.success(request, 'Appointment rejected.')
        
        elif action == 'complete':
            appointment.status = 'completed'
            appointment.save()
            messages.success(request, 'Appointment marked as completed.')
        
        elif action == 'reschedule':
            new_date = request.POST.get('new_date')
            new_time_start = request.POST.get('new_time_start')
            new_time_end = request.POST.get('new_time_end')
            
            if new_date and new_time_start:
                from datetime import datetime
                appointment.appointment_date = datetime.strptime(new_date, '%Y-%m-%d').date()
                appointment.time_slot_start = datetime.strptime(new_time_start, '%H:%M').time()
                if new_time_end:
                    appointment.time_slot_end = datetime.strptime(new_time_end, '%H:%M').time()
                appointment.status = 'rescheduled'
                appointment.admin_notes += f"\nRescheduled on {date.today()}"
                appointment.save()
                messages.success(request, 'Appointment rescheduled!')
        
        elif action == 'update_notes':
            appointment.admin_notes = request.POST.get('admin_notes', '')
            appointment.save()
            messages.success(request, 'Notes updated.')
        
        return redirect('dashboard:appointment_detail', booking_id=booking_id)
    
    context = {
        'appointment': appointment,
        'can_manage': can_manage,
    }
    return render(request, 'dashboard/appointment_detail.html', context)


@login_required
def manage_doctors(request):
    """Manage doctors (admin only)"""
    if not request.user.is_admin_user:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    doctors = Doctor.objects.all().select_related('user')
    
    context = {
        'doctors': doctors,
    }
    return render(request, 'dashboard/manage_doctors.html', context)


@login_required
def add_doctor(request):
    """Add a new doctor (admin only)"""
    if not (request.user.is_admin_user or request.user.is_doctor_manager):
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    from .forms import AddDoctorUserForm, AddDoctorProfileForm
    
    if request.method == 'POST':
        # Create a mutable copy of POST data
        post_data = request.POST.copy()
        
        # Auto-generate username from email if not provided
        if not post_data.get('username') and post_data.get('email'):
            email = post_data.get('email')
            base_username = email.split('@')[0]
            import uuid
            # Append short random string to ensure uniqueness
            username = f"{base_username}_{uuid.uuid4().hex[:4]}"
            post_data['username'] = username

        user_form = AddDoctorUserForm(post_data, request.FILES)
        profile_form = AddDoctorProfileForm(post_data)
        
        if user_form.is_valid() and profile_form.is_valid():
            user = user_form.save(commit=False)
            user.role = 'doctor'
            user.save()
            
            doctor = profile_form.save(commit=False)
            doctor.user = user
            doctor.save()
            
            messages.success(request, f'Doctor {user.get_full_name()} added. Please set the weekly schedule now.')
            from django.urls import reverse
            return redirect(f"{reverse('doctors:manage_schedule')}?doctor_id={doctor.id}")
    else:
        user_form = AddDoctorUserForm()
        profile_form = AddDoctorProfileForm()
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
    }
    return render(request, 'dashboard/add_doctor.html', context)


@login_required
def edit_doctor(request, pk):
    """Edit existing doctor (admin only)"""
    if not (request.user.is_admin_user or request.user.is_doctor_manager):
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    doctor = get_object_or_404(Doctor, pk=pk)
    from .forms import EditDoctorUserForm, AddDoctorProfileForm
    
    if request.method == 'POST':
        user_form = EditDoctorUserForm(request.POST, request.FILES, instance=doctor.user)
        profile_form = AddDoctorProfileForm(request.POST, instance=doctor)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            
            messages.success(request, f'Doctor {doctor.user.get_full_name()} updated successfully.')
            return redirect('dashboard:manage_doctors')
    else:
        user_form = EditDoctorUserForm(instance=doctor.user)
        profile_form = AddDoctorProfileForm(instance=doctor)
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'doctor': doctor,
        'edit_mode': True
    }
    return render(request, 'dashboard/add_doctor.html', context)


@login_required
def toggle_doctor_status(request, pk):
    """Toggle doctor active status"""
    if not request.user.is_admin_user:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    doctor = get_object_or_404(Doctor, pk=pk)
    doctor.is_active = not doctor.is_active
    doctor.save()
    
    status = 'activated' if doctor.is_active else 'deactivated'
    messages.success(request, f'Doctor {doctor.user.get_full_name()} {status}.')
    return redirect('dashboard:manage_doctors')


@login_required
def manage_users(request):
    """Manage users (admin only)"""
    if not request.user.is_admin_user:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    users = User.objects.all().order_by('-date_joined')
    
    context = {
        'users': users,
        'role_choices': User.ROLE_CHOICES,
    }
    return render(request, 'dashboard/manage_users.html', context)


@login_required
def add_user(request):
    """Add a new user (admin only)"""
    if not request.user.is_admin_user:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    from .forms import AddUserForm
    
    if request.method == 'POST':
        form = AddUserForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            # Role is cleaned data from form
            user.role = form.cleaned_data['role']
            user.save()
            
            # If role is doctor, create empty doctor profile
            if user.role == 'doctor':
                 Doctor.objects.create(
                    user=user,
                    specialization='General',
                    qualifications='MD'
                )
            
            messages.success(request, f'User {user.username} created successfully.')
            return redirect('dashboard:manage_users')
    else:
        form = AddUserForm()
    
    return render(request, 'dashboard/add_user.html', {'form': form})


@login_required
def update_user_role(request, pk):
    """Update user role"""
    if not request.user.is_admin_user:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST':
        user = get_object_or_404(User, pk=pk)
        new_role = request.POST.get('role')
        
        if new_role in dict(User.ROLE_CHOICES):
            old_role = user.role
            user.role = new_role
            user.save()
            
            # If changing to doctor, create doctor profile if not exists
            if new_role == 'doctor' and not hasattr(user, 'doctor_profile'):
                Doctor.objects.create(
                    user=user,
                    specialization='General',
                    qualifications='MD'
                )
            
            messages.success(request, f"User role updated from {old_role} to {new_role}")
        
        return redirect('dashboard:manage_users')
    
    return redirect('dashboard:manage_users')


@login_required
def reports(request):
    """View reports and analytics"""
    if not (request.user.is_admin_user or request.user.is_doctor_manager):
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:home')
    
    today = date.today()
    this_month_start = today.replace(day=1)
    
    # Get statistics
    stats = {
        'total_appointments': Appointment.objects.count(),
        'this_month': Appointment.objects.filter(created_at__gte=this_month_start).count(),
        'pending': Appointment.objects.filter(status='pending').count(),
        'approved': Appointment.objects.filter(status='approved').count(),
        'completed': Appointment.objects.filter(status='completed').count(),
        'cancelled': Appointment.objects.filter(status='cancelled').count(),
    }
    
    # Appointments by doctor
    by_doctor = Appointment.objects.values(
        'doctor__user__first_name', 'doctor__user__last_name'
    ).annotate(count=Count('id')).order_by('-count')[:10]
    
    # Appointments by status
    by_status = Appointment.objects.values('status').annotate(count=Count('id'))
    
    context = {
        'stats': stats,
        'by_doctor': by_doctor,
        'by_status': by_status,
    }
    return render(request, 'dashboard/reports.html', context)
