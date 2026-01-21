from django.urls import path
from . import views

app_name = 'appointments'

urlpatterns = [
    path('book/<slug:slug>/', views.book_appointment, name='book'),
    path('book/<slug:slug>/whatsapp/', views.book_via_whatsapp, name='book_whatsapp'),
    path('confirmation/<str:booking_id>/', views.appointment_confirmation, name='confirmation'),
    path('status/', views.check_booking_status, name='check_status'),
    path('my-appointments/', views.my_appointments, name='my_appointments'),
    path('cancel/<str:booking_id>/', views.cancel_appointment, name='cancel'),
]
