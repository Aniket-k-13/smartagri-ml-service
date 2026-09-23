from rest_framework import serializers

from .models import Report


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = [
            "id",
            "title",
            "report_type",
            "generated_by",
            "status",
            "date_from",
            "date_to",
            "data",
            "created_at",
        ]
        read_only_fields = ["id", "generated_by", "status", "data", "created_at"]
