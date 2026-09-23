"""
Views for the reports app.
"""

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import IsSurveyOfficerOrAdmin
from common.views import EnvelopeMixin

from .models import Report
from .serializers import ReportSerializer


class ReportViewSet(EnvelopeMixin, viewsets.ModelViewSet):
    """
    list, retrieve — survey officers and admins
    create, update, destroy — survey officers and admins
    """

    serializer_class = ReportSerializer
    permission_classes = [IsSurveyOfficerOrAdmin]
    queryset = Report.objects.select_related("generated_by").all()
    filterset_fields = ["report_type", "status"]
    ordering_fields = ["created_at", "title"]

    def perform_create(self, serializer):
        serializer.save(generated_by=self.request.user, status=Report.Status.PENDING)
