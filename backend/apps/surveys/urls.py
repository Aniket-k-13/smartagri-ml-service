"""
URL configuration for the surveys app.

Mounted at: api/survey/
"""

from rest_framework.routers import DefaultRouter

from .views import SurveySubmissionViewSet

router = DefaultRouter()
router.register("submissions", SurveySubmissionViewSet, basename="survey-submission")

urlpatterns = router.urls
