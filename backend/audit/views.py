from rest_framework import mixins, serializers, viewsets
from rest_framework.exceptions import ValidationError

from accounts.models import Role
from accounts.permissions import HasRole

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor = serializers.CharField(source="actor.username", read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "actor", "action", "object_type", "object_id", "changes", "reason", "created_at"]


class AuditLogViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [HasRole]
    role_permissions = {"list": (Role.ADMIN,)}

    def get_queryset(self):
        rows = AuditLog.objects.select_related("actor")
        params = self.request.query_params
        if object_type := params.get("object_type"):
            rows = rows.filter(object_type=object_type)
        if object_id := params.get("object_id"):
            if not object_id.isdigit():
                raise ValidationError({"object_id": "Must be a number."})
            rows = rows.filter(object_id=object_id)
        return rows
