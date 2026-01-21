from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard_home, name='home'),
    path('bookings/', views.booking_requests, name='booking_requests'),
    path('bookings/<str:booking_id>/', views.appointment_detail, name='appointment_detail'),
    path('doctors/', views.manage_doctors, name='manage_doctors'),
    path('doctors/add/', views.add_doctor, name='add_doctor'),
    path('doctors/<int:pk>/edit/', views.edit_doctor, name='edit_doctor'),
    path('doctors/<int:pk>/toggle/', views.toggle_doctor_status, name='toggle_doctor'),
    path('users/', views.manage_users, name='manage_users'),
    path('users/add/', views.add_user, name='add_user'),
    path('users/<int:pk>/role/', views.update_user_role, name='update_user_role'),
    path('reports/', views.reports, name='reports'),
]
