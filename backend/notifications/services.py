from django.contrib.auth import get_user_model

from .models import Notification


class NotificationService:
    @staticmethod
    def notify(user, title, message="", level="info", category="", link=""):
        if user is None:
            return None
        return Notification.objects.create(recipient=user, title=title, message=message, level=level, category=category, link=link)

    @classmethod
    def notify_roles(cls, roles, title, message="", level="info", category="", link=""):
        User = get_user_model()
        return [cls.notify(u, title, message, level, category, link) for u in User.objects.filter(role__in=roles, is_active=True)]
