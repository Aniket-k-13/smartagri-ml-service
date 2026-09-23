from django.contrib import admin

from .models import SurveySubmission


@admin.register(SurveySubmission)
class SurveySubmissionAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "farmer",
        "survey_officer",
        "crop",
        "status",
        "created_at",
    ]
    list_filter = ["status", "crop"]
    search_fields = ["farmer__username", "survey_officer__username", "crop__name"]
    readonly_fields = ["created_at", "updated_at"]
