from django.urls import path
from . import views

app_name = 'public'

urlpatterns = [
    path('', views.home, name='home'),
    path('hotel/', views.hotel, name='hotel'),
    path('rooms/', views.rooms, name='rooms'),
    path('halls/', views.halls, name='halls'),
    path('gallery/', views.gallery, name='gallery'),
    path('contacts/', views.contacts, name='contacts'),
    path('rooms/<slug:slug>/', views.room_detail, name='room_detail'),
]
