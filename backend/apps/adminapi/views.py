"""
apps/adminapi/views.py
-----------------------
Admin-only API views: dashboard summary, crop/stage/product CRUD, employee management.
"""
from django.db.models import Count
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsAdminRole
from apps.accounts.roles import Roles
from apps.crops.models import Crop, CropStage, Product, StageProduct
from apps.crops.serializers import (
    CropSerializer, CropStageSerializer, ProductSerializer, StageProductSerializer
)
from apps.surveys.models import SurveySubmission
from apps.recommendations.models import MLPrediction

from .serializers import AdminDashboardSerializer, EmployeeSerializer
from common.views import EnvelopeMixin, ProtectedDestroyMixin


class AdminDashboardView(EnvelopeMixin, APIView):
    """GET /api/admin/dashboard/ — summary counts for the admin UI."""
    permission_classes = [IsAdminRole]

    def get(self, request):
        data = {
            "total_farmers": User.objects.filter(role=Roles.FARMER).count(),
            "total_survey_officers": User.objects.filter(role=Roles.SURVEY_OFFICER).count(),
            "total_surveys": SurveySubmission.objects.count(),
            "total_ml_predictions": MLPrediction.objects.count(),
        }
        return Response(AdminDashboardSerializer(data).data)


# ── Crop CRUD ──────────────────────────────────────────────────────────────────
class AdminCropListView(EnvelopeMixin, generics.ListCreateAPIView):
    queryset = Crop.objects.all()
    serializer_class = CropSerializer
    permission_classes = [IsAdminRole]


class AdminCropDetailView(EnvelopeMixin, ProtectedDestroyMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Crop.objects.all()
    serializer_class = CropSerializer
    permission_classes = [IsAdminRole]


# ── CropStage CRUD ────────────────────────────────────────────────────────────
class AdminCropStageListView(EnvelopeMixin, generics.ListCreateAPIView):
    queryset = CropStage.objects.select_related("crop").all()
    serializer_class = CropStageSerializer
    permission_classes = [IsAdminRole]


class AdminCropStageDetailView(EnvelopeMixin, ProtectedDestroyMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = CropStage.objects.all()
    serializer_class = CropStageSerializer
    permission_classes = [IsAdminRole]


# ── Product CRUD ───────────────────────────────────────────────────────────────
class AdminProductListView(EnvelopeMixin, generics.ListCreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAdminRole]


class AdminProductDetailView(EnvelopeMixin, ProtectedDestroyMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAdminRole]


# ── StageProduct CRUD ─────────────────────────────────────────────────────────
class AdminStageProductListView(EnvelopeMixin, generics.ListCreateAPIView):
    queryset = StageProduct.objects.select_related("stage", "product").all()
    serializer_class = StageProductSerializer
    permission_classes = [IsAdminRole]


class AdminStageProductDetailView(EnvelopeMixin, ProtectedDestroyMixin, generics.RetrieveDestroyAPIView):
    queryset = StageProduct.objects.all()
    serializer_class = StageProductSerializer
    permission_classes = [IsAdminRole]


# ── Employee management ───────────────────────────────────────────────────────
class AdminEmployeeListView(EnvelopeMixin, generics.ListCreateAPIView):
    """List all survey officers and create new ones."""
    serializer_class = EmployeeSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        return User.objects.filter(role=Roles.SURVEY_OFFICER).order_by("username")

    def perform_create(self, serializer):
        serializer.save(role=Roles.SURVEY_OFFICER)


class AdminEmployeeDetailView(EnvelopeMixin, generics.RetrieveUpdateAPIView):
    """Get or update a survey officer."""
    serializer_class = EmployeeSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        return User.objects.filter(role=Roles.SURVEY_OFFICER)
