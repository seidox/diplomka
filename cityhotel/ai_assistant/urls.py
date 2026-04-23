from django.urls import path
from . import views

app_name = 'ai_assistant'

urlpatterns = [
    path('ping/', views.ping, name='ping'),
    path('chat/', views.chat, name='chat'),
]
