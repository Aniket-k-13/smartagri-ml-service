"""
Views for the accounts app.

Endpoints:
    POST  /api/accounts/register/        — public registration
    POST  /api/accounts/login/           — obtain JWT tokens
    POST  /api/accounts/login/refresh/   — refresh access token
    POST  /api/accounts/login/verify/    — verify token validity
    GET/PATCH /api/accounts/me/          — authenticated user profile
    POST  /api/accounts/change-password/ — change own password
"""

from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import (
    ChangePasswordSerializer,
    SmartAgriTokenObtainPairSerializer,
    UserMeSerializer,
    UserRegistrationSerializer,
)

class SmartAgriTokenObtainPairView(TokenObtainPairView):
    serializer_class = SmartAgriTokenObtainPairSerializer


class RegisterView(generics.CreateAPIView):
    """
    POST /api/accounts/register/

    Open endpoint: creates farmer or survey_officer accounts.
    Admin accounts cannot be registered here.
    """

    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "success": True,
                "data": {
                    "id": user.pk,
                    "username": user.username,
                    "role": user.role,
                    "message": "Account created successfully.",
                },
            },
            status=status.HTTP_201_CREATED,
        )


class MeView(generics.RetrieveUpdateAPIView):
    """
    GET  /api/accounts/me/  — retrieve own profile
    PATCH /api/accounts/me/ — update own profile (partial)
    """

    serializer_class = UserMeSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return super().update(request, *args, **kwargs)


class ChangePasswordView(APIView):
    """
    POST /api/accounts/change-password/

    Requires authentication. Validates old password before setting new one.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"success": True, "data": {"message": "Password changed successfully."}},
            status=status.HTTP_200_OK,
        )
