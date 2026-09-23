"""
Views for the crops app.

Crop master data is read-only for farmers; survey officers and admins
can create/update/delete.
"""

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from common.views import EnvelopeMixin, ProtectedDestroyMixin

from apps.accounts.permissions import IsSurveyOfficerOrAdmin

from .models import Crop
from .serializers import CropSerializer


class CropViewSet(EnvelopeMixin, ProtectedDestroyMixin, viewsets.ModelViewSet):
    """
    list, retrieve — all authenticated users
    create, update, destroy — survey officers and admins only
    """

    serializer_class = CropSerializer
    queryset = Crop.objects.all()
    search_fields = ["name", "local_name", "season"]
    ordering_fields = ["name", "created_at"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [IsSurveyOfficerOrAdmin()]
