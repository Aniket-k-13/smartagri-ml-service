"""
apps/adminapi/urls.py
----------------------
Mounted at: api/admin/
"""
from django.urls import path

from .views import (
    AdminDashboardView,
    AdminCropListView, AdminCropDetailView,
    AdminCropStageListView, AdminCropStageDetailView,
    AdminProductListView, AdminProductDetailView,
    AdminStageProductListView, AdminStageProductDetailView,
    AdminEmployeeListView, AdminEmployeeDetailView,
)

urlpatterns = [
    # Dashboard
    path("dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
    # Crops
    path("crops/", AdminCropListView.as_view(), name="admin-crops-list"),
    path("crops/<int:pk>/", AdminCropDetailView.as_view(), name="admin-crops-detail"),
    # Stages
    path("stages/", AdminCropStageListView.as_view(), name="admin-stages-list"),
    path("stages/<int:pk>/", AdminCropStageDetailView.as_view(), name="admin-stages-detail"),
    # Products
    path("products/", AdminProductListView.as_view(), name="admin-products-list"),
    path("products/<int:pk>/", AdminProductDetailView.as_view(), name="admin-products-detail"),
    # Stage-products
    path("stage-products/", AdminStageProductListView.as_view(), name="admin-stage-products-list"),
    path("stage-products/<int:pk>/", AdminStageProductDetailView.as_view(), name="admin-stage-products-detail"),
    # Employees
    path("employees/", AdminEmployeeListView.as_view(), name="admin-employees-list"),
    path("employees/<int:pk>/", AdminEmployeeDetailView.as_view(), name="admin-employees-detail"),
]
