"""
Views for the recommendations app.

MLPrediction records are read-only from the API perspective — they are
created automatically by the survey workflow.
"""

from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from common.views import EnvelopeMixin

from .models import MLPrediction
from .serializers import MLPredictionSerializer


class MLPredictionViewSet(
    EnvelopeMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    """
    Read-only viewset for ML predictions.
    Farmers see predictions for their own surveys.
    Officers/admins see all predictions.
    """

    serializer_class = MLPredictionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = MLPrediction.objects.select_related("survey__farmer", "survey__crop")
        if getattr(user, "role", None) in ("survey_officer", "admin") or user.is_staff:
            return qs.all()
        return qs.filter(survey__farmer=user)
