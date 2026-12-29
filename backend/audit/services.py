from .models import AuditLog


def record(actor, action, obj, changes=None, reason=""):
    """Call inside the same transaction as the change, so both succeed or neither does."""
    AuditLog.objects.create(
        actor=actor, action=action, object_type=obj._meta.model_name,
        object_id=obj.pk, changes=changes or {}, reason=reason,
    )
