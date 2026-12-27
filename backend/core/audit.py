from django.apps import apps


class AuditService:
    """Writes immutable audit entries for create/update/delete and sensitive reads."""

    @staticmethod
    def client_ip(request):
        if request is None:
            return None
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        return (forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")) or None

    @classmethod
    def log(cls, request, action, entity, entity_id="", detail=None, user=None):
        AuditLog = apps.get_model("accounts", "AuditLog")
        actor = user or (getattr(request, "user", None) if request is not None else None)
        if actor is not None and not getattr(actor, "is_authenticated", False):
            actor = None
        return AuditLog.objects.create(
            user=actor, action=action, entity=entity, entity_id=str(entity_id),
            ip_address=cls.client_ip(request), detail=detail or {},
        )
