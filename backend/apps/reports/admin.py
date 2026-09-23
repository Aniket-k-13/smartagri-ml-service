from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["title", "report_type", "generated_by", "status", "created_at"]
    list_filter = ["report_type", "status"]
    search_fields = ["title", "generated_by__username"]
    readonly_fields = ["generated_by", "status", "data", "created_at"]
