"""
apps/adminapi/serializers.py
-----------------------------
Serializers for admin-specific views.
"""
from rest_framework import serializers
from apps.accounts.models import User
from apps.accounts.roles import Roles


class AdminDashboardSerializer(serializers.Serializer):
    """Read-only summary returned by the admin dashboard endpoint."""
    total_farmers = serializers.IntegerField()
    total_survey_officers = serializers.IntegerField()
    total_surveys = serializers.IntegerField()
    total_ml_predictions = serializers.IntegerField()


class EmployeeSerializer(serializers.ModelSerializer):
    """Admin view of survey officers (employees)."""

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "phone", "role", "is_active", "date_joined"]
        read_only_fields = ["id", "date_joined"]

    def validate_role(self, value):
        if value == Roles.ADMIN:
            raise serializers.ValidationError("Cannot set role to admin via this endpoint.")
        return value
