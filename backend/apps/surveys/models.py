"""
Models for the surveys app.

SurveySubmission — a field survey conducted by a survey officer for a farmer.
On creation the system calls the ML service and stores results as MLPrediction
(in the recommendations app).
"""

from django.conf import settings
from django.db import models


class SurveySubmission(models.Model):
    """
    Represents a single field survey conducted by a survey officer.

    The leaf image + soil data are collected in the field.
    After saving, apps/surveys/services.py builds the ML payload and
    apps/recommendations/ml_client.py calls the Hugging Face Space.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    # Who was surveyed and who conducted the survey
    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="surveys_as_farmer",
        help_text="The farmer being surveyed",
    )
    survey_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="surveys_conducted",
        help_text="The officer who conducted the survey",
    )

    # Field data
    leaf_image = models.ImageField(upload_to="surveys/leaf_images/%Y/%m/")
    crop = models.ForeignKey(
        "crops.Crop",
        on_delete=models.PROTECT,
        related_name="surveys",
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)

    # Soil data
    ph = models.DecimalField(max_digits=4, decimal_places=2, help_text="Soil pH")
    nitrogen = models.DecimalField(max_digits=7, decimal_places=2, help_text="N kg/ha")
    phosphorus = models.DecimalField(max_digits=7, decimal_places=2, help_text="P kg/ha")
    potassium = models.DecimalField(max_digits=7, decimal_places=2, help_text="K kg/ha")

    # Optional base schedule override (JSON string passed to ML)
    base_schedule_str = models.TextField(
        blank=True,
        default="",
        help_text="JSON string describing the base fertiliser schedule",
    )

    # Status tracking
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Survey Submission"
        verbose_name_plural = "Survey Submissions"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Survey #{self.pk} — {self.crop} for {self.farmer.username}"
