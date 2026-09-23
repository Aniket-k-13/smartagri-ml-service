"""
URL configuration for the accounts app.

Mounted at: api/accounts/
"""

from django.urls import path
from rest_framework_simplejwt.views import (
    TokenRefreshView,
    TokenVerifyView,
)

from .views import ChangePasswordView, MeView, RegisterView, SmartAgriTokenObtainPairView

urlpatterns = [
    # Public
    path("register/", RegisterView.as_view(), name="accounts-register"),
    # JWT auth
    path("login/", SmartAgriTokenObtainPairView.as_view(), name="accounts-login"),
    path("login/refresh/", TokenRefreshView.as_view(), name="accounts-token-refresh"),
    path("login/verify/", TokenVerifyView.as_view(), name="accounts-token-verify"),
    # Authenticated user self-service
    path("me/", MeView.as_view(), name="accounts-me"),
    path("change-password/", ChangePasswordView.as_view(), name="accounts-change-password"),
]
