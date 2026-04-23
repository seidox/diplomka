from django.conf import settings
from django.db import models

from public.models import RoomType


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "CONFIRMED", "Подтверждено"
        CANCELLED = "CANCELLED", "Отменено"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="hotel_bookings",
        help_text="Пользователь сайта, если бронь создана из личного кабинета",
    )
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="site_bookings")
    check_in = models.DateField()
    check_out = models.DateField()
    guests = models.PositiveIntegerField(default=1)
    guest_name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    comment = models.TextField(blank=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(max_length=10, default="KZT")
    room_number = models.CharField(max_length=20, blank=True, help_text="Номер комнаты, выданный PMS")
    pms_id = models.PositiveIntegerField(null=True, blank=True, help_text="ID бронирования в PMS")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"#{self.id} {self.guest_name} {self.check_in}-{self.check_out}"
