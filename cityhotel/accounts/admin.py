from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "phone", "email_confirmed")
    list_filter = ("role", "email_confirmed")
    search_fields = ("user__username", "user__email", "phone")
