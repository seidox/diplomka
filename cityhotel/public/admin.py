from django.contrib import admin
from .models import RoomType, Hall


@admin.register(RoomType)
class RoomTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'max_guests', 'bed_type', 'is_active', 'sort_order')
    list_filter = ('bed_type', 'is_active', 'family_friendly')
    search_fields = ('name', 'short_description')
    ordering = ('sort_order', 'name')


@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ('name', 'capacity_theatre', 'capacity_classroom', 'is_active', 'sort_order')
    list_filter = ('is_active', 'has_projector', 'has_sound_system', 'has_natural_light')
    search_fields = ('name', 'short_description')
    ordering = ('sort_order', 'name')
