from django.db import connection
from django.db.models import Count
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.models import Branch, Role
from appointments.models import Appointment
from lab.models import LabOrder


@extend_schema(responses=dict)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return Response({"status": "ok"})


def _counts(queryset, branch_field):
    table = {}
    for row in queryset.values(branch_field, "status").annotate(total=Count("id")).order_by():
        table.setdefault(row[branch_field], {})[row["status"]] = row["total"]
    return table


@extend_schema(responses=dict)
@api_view(["GET"])
def dashboard(request):
    if request.user.role != Role.ADMIN:
        raise PermissionDenied()
    today = timezone.localdate()
    appointments = _counts(Appointment.objects.filter(session__date=today), "session__branch")
    pending = _counts(LabOrder.objects.exclude(status__in=["APPROVED", "CANCELLED"]), "branch")
    return Response({
        "date": today,
        "branches": [
            {
                "id": branch.pk,
                "name": branch.name,
                "appointments_today": appointments.get(branch.pk, {}),
                "pending_lab_orders": pending.get(branch.pk, {}),
            }
            for branch in Branch.objects.all()
        ],
    })
