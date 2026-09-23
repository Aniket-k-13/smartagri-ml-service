"""
DRF permission classes based on user roles.

Available classes:
    IsFarmer
    IsSurveyOfficer
    IsAdminRole
    IsSurveyOfficerOrAdmin
    IsOwnerOrSurveyOfficerOrAdmin
"""

from rest_framework.permissions import BasePermission

from .roles import Roles


class IsFarmer(BasePermission):
    """Allow access only to authenticated users with the 'farmer' role."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Roles.FARMER
        )


class IsSurveyOfficer(BasePermission):
    """Allow access only to authenticated users with the 'survey_officer' role."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Roles.SURVEY_OFFICER
        )


class IsAdminRole(BasePermission):
    """Allow access only to authenticated users with the 'admin' role."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Roles.ADMIN
        )


class IsSurveyOfficerOrAdmin(BasePermission):
    """Allow access to survey officers and admins."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (Roles.SURVEY_OFFICER, Roles.ADMIN)
        )


class IsOwnerOrSurveyOfficerOrAdmin(BasePermission):
    """
    Object-level permission: the object's farmer must match the requesting
    user, OR the requesting user is a survey officer / admin.
    The object must expose a `farmer` attribute that is a User instance.
    """

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.role in (Roles.SURVEY_OFFICER, Roles.ADMIN):
            return True
        # For farmer-owned objects the owner is stored as obj.farmer (User)
        owner = getattr(obj, "farmer", None) or getattr(obj, "user", None)
        return owner == user
