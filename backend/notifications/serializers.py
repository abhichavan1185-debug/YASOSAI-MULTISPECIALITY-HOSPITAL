from core.serializers import BaseModelSerializer

from .models import Notification


class NotificationSerializer(BaseModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "level", "category", "link", "is_read", "read_at", "created_at"]
