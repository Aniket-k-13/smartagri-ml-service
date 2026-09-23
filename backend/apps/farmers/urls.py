"""
URL configuration for the farmers app.

Mounted at: api/farmer/
"""

from rest_framework.routers import DefaultRouter

from .views import FarmProfileViewSet, FarmerProfileViewSet

router = DefaultRouter()
router.register("profiles", FarmerProfileViewSet, basename="farmer-profile")
router.register("farms", FarmProfileViewSet, basename="farm-profile")

urlpatterns = router.urls
