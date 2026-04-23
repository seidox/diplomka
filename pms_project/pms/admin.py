from django.contrib import admin
from .models import RoomType, Room, RoomRate, Guest, Booking, Payment


@admin.register(RoomType)
class RoomTypeAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'max_capacity', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('code', 'name')


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('number', 'room_type', 'floor', 'is_active')
    list_filter = ('room_type', 'is_active')
    search_fields = ('number',)


@admin.register(RoomRate)
class RoomRateAdmin(admin.ModelAdmin):
    list_display = ('room_type', 'guests_count', 'price', 'currency', 'is_active')
    list_filter = ('room_type', 'guests_count', 'is_active')


@admin.register(Guest)
class GuestAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'phone', 'email', 'created_at')
    search_fields = ('first_name', 'last_name', 'phone', 'email')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'guest', 'room', 'room_type', 'arrival_date', 'departure_date',
                    'guests_count', 'status', 'source', 'total_price')
    list_filter = ('status', 'source', 'room_type', 'arrival_date', 'departure_date')
    search_fields = ('guest__first_name', 'guest__last_name', 'room__number')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('booking', 'amount', 'method', 'created_at')
    list_filter = ('method', 'created_at')
    search_fields = ('booking__id',)
