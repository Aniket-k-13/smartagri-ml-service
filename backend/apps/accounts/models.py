"""
Custom User model for SmartAgri Advisor.

Extends Django's AbstractUser so we get all built-in auth machinery
(password hashing, sessions, admin integration) while adding a 'role'
field that controls access throughout the platform.

The admin role CANNOT be created via the public registration endpoint —
it must be created via `manage.py createsuperuser` or the Django admin.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models

from .roles import Roles


class User(AbstractUser):
    """
    Platform user.

    Fields inherited from AbstractUser:
        username, email, first_name, last_name,
        is_active, is_staff, is_superuser, date_joined, last_login, password
    """

    role = models.CharField(
        max_length=20,
        choices=Roles.CHOICES,
        default=Roles.FARMER,
    )
    phone = models.CharField(max_length=20, blank=True)

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    # ------------------------------------------------------------------
    # Convenience properties
    # ------------------------------------------------------------------
    @property
    def is_farmer(self):
        return self.role == Roles.FARMER

    @property
    def is_survey_officer(self):
        return self.role == Roles.SURVEY_OFFICER

    @property
    def is_admin_role(self):
        return self.role == Roles.ADMIN
