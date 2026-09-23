"""
Django admin for the farmers app.
"""

from django.contrib import admin

from .models import FarmProfile, FarmerProfile


@admin.register(FarmerProfile)
class FarmerProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "state", "district", "village", "created_at"]
    search_fields = ["user__username", "user__email", "village", "district"]
    list_filter = ["state"]


@admin.register(FarmProfile)
class FarmProfileAdmin(admin.ModelAdmin):
    list_display = ["name", "farmer", "area_acres", "soil_type", "created_at"]
    search_fields = ["name", "farmer__username"]
    list_filter = ["soil_type"]
