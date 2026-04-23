from django.urls import include, path

from . import views

app_name = 'pms'

urlpatterns = [
    path('', views.calendar_view, name='calendar'),
    path('inhouse/', views.inhouse_view, name='inhouse'),
    path('arrivals/', views.arrivals_view, name='arrivals'),
    path('departures/', views.departures_view, name='departures'),

    path('payments/', views.payments_view, name='payments'),

    path('bookings/', views.bookings_list_view, name='bookings_list'),
    path('bookings/new/', views.booking_create_view, name='booking_create'),
    path('bookings/<int:pk>/', views.booking_detail_view, name='booking_detail'),
    path('bookings/<int:pk>/edit/', views.booking_edit_view, name='booking_edit'),
    path('bookings/<int:pk>/checkin/', views.booking_checkin_view, name='booking_checkin'),
    path('bookings/<int:pk>/checkout/', views.booking_checkout_view, name='booking_checkout'),
    path('bookings/<int:pk>/cancel/', views.booking_cancel_view, name='booking_cancel'),

    path('payments/<int:pk>/cancel/', views.payment_cancel_view, name='payment_cancel'),
    path('payments/<int:pk>/edit/', views.payment_edit_view, name='payment_edit'),
    path('bookings/<int:booking_id>/payments/add/', views.payment_create_view, name='payment_add'),

    path('api/', include('api.urls')),
]
