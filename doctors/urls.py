from django.urls import path
from . import views

app_name = 'doctors'

urlpatterns = [
    path('', views.doctor_list, name='list'),
    path('profile/<slug:slug>/', views.doctor_profile, name='profile'),
    path('profile/<slug:slug>/slots/', views.get_available_slots, name='available_slots'),
    path('schedule/', views.manage_schedule, name='manage_schedule'),
    path('dayoffs/', views.manage_dayoffs, name='manage_dayoffs'),
    path('dayoffs/<int:pk>/delete/', views.delete_dayoff, name='delete_dayoff'),
]
