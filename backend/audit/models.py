from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Append-only history. A database trigger blocks UPDATE and DELETE."""

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    action = models.CharField(max_length=50)
    object_type = models.CharField(max_length=30)
    object_id = models.PositiveBigIntegerField()
    changes = models.JSONField(default=dict)
    reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["object_type", "object_id"])]
