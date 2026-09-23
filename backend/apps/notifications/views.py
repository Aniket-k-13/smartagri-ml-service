"""
Views for the notifications app.
"""

from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from common.views import EnvelopeMixin

from .models import Notification
from .serializers import NotificationSerializer


class NotificationViewSet(
    EnvelopeMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """
    list     — list own notifications (unread first)
    retrieve — retrieve a single notification
    partial_update — mark as read (PATCH {is_read: true})
    mark_all_read — custom action: POST /notifications/mark-all-read/
    """

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)

    @action(detail=False, methods=["post"], url_path="mark-all-read")
    def mark_all_read(self, request, *args, **kwargs):
        updated = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"success": True, "data": {"marked_read": updated}})
