"""
Views for the farmers app.
"""

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from common.views import EnvelopeMixin, ProtectedDestroyMixin

from .models import FarmProfile, FarmerProfile
from .serializers import FarmProfileSerializer, FarmerProfileSerializer


class FarmerProfileViewSet(EnvelopeMixin, viewsets.ModelViewSet):
    """CRUD for FarmerProfile. A farmer can only access their own profile."""

    serializer_class = FarmerProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or getattr(user, "role", None) in ("survey_officer", "admin"):
            return FarmerProfile.objects.select_related("user").all()
        return FarmerProfile.objects.filter(user=user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class FarmProfileViewSet(EnvelopeMixin, ProtectedDestroyMixin, viewsets.ModelViewSet):
    """CRUD for FarmProfile. Farmers see only their own farms."""

    serializer_class = FarmProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or getattr(user, "role", None) in ("survey_officer", "admin"):
            return FarmProfile.objects.select_related("farmer").all()
        return FarmProfile.objects.filter(farmer=user)

    def perform_create(self, serializer):
        serializer.save(farmer=self.request.user)
