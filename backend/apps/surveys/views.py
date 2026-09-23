"""
Views for the surveys app.

SurveySubmissionViewSet handles survey creation (which triggers ML) and listing.
"""

import logging

from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsSurveyOfficerOrAdmin
from common.views import EnvelopeMixin

from .models import SurveySubmission
from .serializers import SurveySubmissionCreateSerializer, SurveySubmissionSerializer
from .services import build_ml_request_payload

logger = logging.getLogger(__name__)


class SurveySubmissionViewSet(EnvelopeMixin, viewsets.ModelViewSet):
    """
    list   — farmers see own surveys; officers/admins see all
    create — survey officers and admins only; triggers ML call
    retrieve, update, destroy — officers/admins only
    """

    serializer_class = SurveySubmissionSerializer

    def get_serializer_class(self):
        if self.action == "create":
            return SurveySubmissionCreateSerializer
        return SurveySubmissionSerializer

    def get_permissions(self):
        if self.action == "list":
            return [IsAuthenticated()]
        if self.action == "retrieve":
            return [IsAuthenticated()]
        return [IsSurveyOfficerOrAdmin()]

    def get_queryset(self):
        user = self.request.user
        qs = SurveySubmission.objects.select_related(
            "farmer", "survey_officer", "crop"
        )
        if getattr(user, "role", None) in ("survey_officer", "admin") or user.is_staff:
            return qs.all()
        return qs.filter(farmer=user)

    def perform_create(self, serializer):
        """Save survey, then trigger the ML call asynchronously-ish."""
        survey = serializer.save(
            survey_officer=self.request.user,
            status=SurveySubmission.Status.PENDING,
        )
        self._trigger_ml(survey)

    def _trigger_ml(self, survey: SurveySubmission):
        """
        Call the ML service and store the result as an MLPrediction.
        Errors are caught so the survey is never lost even if ML fails.
        """
        from apps.recommendations.ml_client import MLServiceClient
        from apps.recommendations.models import MLPrediction

        survey.status = SurveySubmission.Status.PROCESSING
        survey.save(update_fields=["status"])

        try:
            payload = build_ml_request_payload(survey)
            client = MLServiceClient()
            result = client.predict(**payload)

            MLPrediction.objects.create(
                survey=survey,
                health_label=result.get("health_label", ""),
                confidence=result.get("confidence", ""),
                timing_flag=result.get("timing_flag", ""),
                dosage_factor=result.get("dosage_factor", ""),
                final_recommendation=result.get("final_recommendation", ""),
                status=MLPrediction.Status.SUCCESS,
            )
            survey.status = SurveySubmission.Status.COMPLETED
        except Exception as exc:  # noqa: BLE001
            logger.exception("ML call failed for survey #%s: %s", survey.pk, exc)
            MLPrediction.objects.create(
                survey=survey,
                status=MLPrediction.Status.FAILED,
                error_message=str(exc),
            )
            survey.status = SurveySubmission.Status.FAILED

        survey.save(update_fields=["status"])
