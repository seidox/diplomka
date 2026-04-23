from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "guest_name",
        "room_type",
        "check_in",
        "check_out",
        "status",
        "total_price",
        "currency",
        "pms_id",
    )
    list_filter = ("status", "currency", "check_in", "check_out")
    search_fields = ("guest_name", "email", "phone", "room_number")
    autocomplete_fields = ("room_type", "user")
