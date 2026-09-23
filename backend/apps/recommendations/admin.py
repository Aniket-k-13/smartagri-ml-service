from django.contrib import admin

from .models import MLPrediction


@admin.register(MLPrediction)
class MLPredictionAdmin(admin.ModelAdmin):
    list_display = ["id", "survey", "health_label", "status", "created_at"]
    list_filter = ["status"]
    search_fields = ["survey__farmer__username", "health_label"]
    readonly_fields = [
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
