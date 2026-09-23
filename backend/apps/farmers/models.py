"""
Models for the farmers app.

FarmerProfile  — extended profile for a farmer user
FarmProfile    — one or more farms owned by a farmer
"""

from django.conf import settings
from django.db import models


class FarmerProfile(models.Model):
    """
    Extended profile for a User with role=farmer.
    One-to-one with the custom User model.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="farmer_profile",
    )
    state = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    village = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    aadhaar_last4 = models.CharField(max_length=4, blank=True, help_text="Last 4 digits of Aadhaar")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Farmer Profile"
        verbose_name_plural = "Farmer Profiles"

    def __str__(self):
        return f"Profile of {self.user.username}"


class FarmProfile(models.Model):
    """
    A farm owned by a farmer. A farmer can have multiple farms.
    """

    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="farms",
    )
    name = models.CharField(max_length=200)
    area_acres = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    soil_type = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Farm Profile"
        verbose_name_plural = "Farm Profiles"

    def __str__(self):
        return f"{self.name} (farmer: {self.farmer.username})"
