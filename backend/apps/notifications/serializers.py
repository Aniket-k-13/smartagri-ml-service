from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "recipient",
            "title",
            "body",
            "level",
            "is_read",
            "related_survey_id",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "recipient",
            "title",
            "body",
            "level",
            "related_survey_id",
            "created_at",
        ]
