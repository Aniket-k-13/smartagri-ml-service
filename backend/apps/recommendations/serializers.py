from rest_framework import serializers

from .models import MLPrediction


class MLPredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MLPrediction
        fields = [
            "id",
            "survey",
            "health_label",
            "confidence",
            "timing_flag",
            "dosage_factor",
            "final_recommendation",
            "status",
            "error_message",
            "created_at",
        ]
        read_only_fields = fields
