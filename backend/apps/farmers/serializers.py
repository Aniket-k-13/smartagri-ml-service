"""
Serializers for the farmers app.
"""

from rest_framework import serializers

from .models import FarmProfile, FarmerProfile


class FarmerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = FarmerProfile
        fields = [
            "id",
            "user",
            "state",
            "district",
            "village",
            "pincode",
            "aadhaar_last4",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]


class FarmProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = FarmProfile
        fields = [
            "id",
            "farmer",
            "name",
            "area_acres",
            "latitude",
            "longitude",
            "soil_type",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "farmer", "created_at", "updated_at"]
