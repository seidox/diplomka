from django.conf import settings
from django.db import models


class Profile(models.Model):
    class Roles(models.TextChoices):
        GUEST = "GUEST", "Гость"
        ADMIN = "ADMIN", "Администратор"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=10, choices=Roles.choices, default=Roles.GUEST)
    phone = models.CharField(max_length=50, blank=True, verbose_name="Телефон")
    email_confirmed = models.BooleanField(default=False)
    email_confirm_code = models.CharField(max_length=12, blank=True)
    email_confirm_sent_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
