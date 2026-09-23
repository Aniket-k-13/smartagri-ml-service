"""
URL configuration for the recommendations app.

Mounted at: api/recommendations/
"""

from rest_framework.routers import DefaultRouter

from .views import MLPredictionViewSet

router = DefaultRouter()
router.register("predictions", MLPredictionViewSet, basename="ml-prediction")

urlpatterns = router.urls
