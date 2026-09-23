"""
Django admin registration for the accounts app.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """Extend the built-in UserAdmin to expose the role and phone fields."""

    fieldsets = DjangoUserAdmin.fieldsets + (
        ("SmartAgri", {"fields": ("role", "phone")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("SmartAgri", {"fields": ("role", "phone")}),
    )
    list_display = [
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "is_active",
        "date_joined",
    ]
    list_filter = ["role", "is_active", "is_staff"]
    search_fields = ["username", "email", "first_name", "last_name", "phone"]
