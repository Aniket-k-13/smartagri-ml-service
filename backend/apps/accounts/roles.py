"""
Role constants for the SmartAgri platform.

Usage:
    from apps.accounts.roles import Roles
    if user.role == Roles.FARMER:
        ...
"""


class Roles:
    FARMER = "farmer"
    SURVEY_OFFICER = "survey_officer"
    ADMIN = "admin"

    CHOICES = [
        (FARMER, "Farmer"),
        (SURVEY_OFFICER, "Survey Officer"),
        (ADMIN, "Admin"),
    ]
