from django.urls import path

from . import views

app_name = "booking"

urlpatterns = [
    path("search/", views.search, name="search"),
    path("results/", views.results, name="results"),
    path("room/<slug:slug>/", views.room_detail, name="room_detail"),
    path("room/<slug:slug>/book/", views.book_room, name="book_room"),
    path("confirmation/<int:pk>/", views.booking_confirmation, name="confirmation"),
]
