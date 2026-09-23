"""
Models for the recommendations app.

MLPrediction — stores the result (or failure) of one ML service call.
Each prediction is linked to the SurveySubmission that triggered it.
"""

from django.db import models


class MLPrediction(models.Model):
    """
    Persisted ML inference result for a single SurveySubmission.
    """

    class Status(models.TextChoices):
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"

    survey = models.OneToOneField(
        "surveys.SurveySubmission",
        on_delete=models.CASCADE,
        related_name="ml_prediction",
    )
    # Raw outputs from the Gradio app
    health_label = models.CharField(max_length=200, blank=True)
    confidence = models.CharField(max_length=100, blank=True)
    timing_flag = models.CharField(max_length=100, blank=True)
    dosage_factor = models.CharField(max_length=100, blank=True)
    final_recommendation = models.TextField(blank=True)

    # Call metadata
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SUCCESS
    )
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "ML Prediction"
        verbose_name_plural = "ML Predictions"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Prediction for Survey #{self.survey_id} ({self.status})"
