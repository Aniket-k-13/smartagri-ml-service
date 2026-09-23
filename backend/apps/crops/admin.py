from django.contrib import admin

from .models import Crop


@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    list_display = ["name", "local_name", "season", "is_active", "created_at"]
    search_fields = ["name", "local_name"]
    list_filter = ["season", "is_active"]
