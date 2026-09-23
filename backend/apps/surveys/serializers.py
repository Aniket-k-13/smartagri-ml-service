"""
Serializers for the surveys app.
"""

from rest_framework import serializers

from .models import SurveySubmission


class SurveySubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SurveySubmission
        fields = [
            "id",
            "farmer",
            "survey_officer",
            "leaf_image",
            "crop",
            "latitude",
            "longitude",
            "ph",
            "nitrogen",
            "phosphorus",
            "potassium",
            "base_schedule_str",
            "status",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "survey_officer",
            "status",
            "created_at",
            "updated_at",
        ]


class SurveySubmissionCreateSerializer(serializers.ModelSerializer):
    """
    Used when creating a new survey submission.
    survey_officer is set from request.user in the view.
    """

    class Meta:
        model = SurveySubmission
        fields = [
            "farmer",
            "leaf_image",
            "crop",
            "latitude",
            "longitude",
            "ph",
            "nitrogen",
            "phosphorus",
            "potassium",
            "base_schedule_str",
            "notes",
        ]
