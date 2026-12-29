from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from accounts.models import Role
from appointments.models import Notification
from appointments.services import Conflict
from audit.services import record

from .models import LabOrder

S = LabOrder.Status

# action: (allowed current statuses, next status, allowed roles)
ACTIONS = {
    "collect": ({S.ORDERED}, S.SAMPLE_COLLECTED, {Role.LAB_TECHNICIAN}),
    "start": ({S.SAMPLE_COLLECTED}, S.IN_PROGRESS, {Role.LAB_TECHNICIAN}),
    "submit": ({S.IN_PROGRESS}, S.AWAITING_APPROVAL, {Role.LAB_TECHNICIAN}),
    "approve": ({S.AWAITING_APPROVAL}, S.APPROVED, {Role.PATHOLOGIST}),
    "reject": ({S.AWAITING_APPROVAL}, S.IN_PROGRESS, {Role.PATHOLOGIST}),
    "cancel": ({S.ORDERED}, S.CANCELLED, {Role.ADMIN, Role.RECEPTIONIST}),
}


@transaction.atomic
def perform(*, order_id, action, user, version, result="", reason=""):
    allowed_from, target, roles = ACTIONS[action]
    if user.role not in roles:
        raise PermissionDenied("Your role cannot do this step.")
    order = LabOrder.objects.select_for_update().get(pk=order_id)
    if order.version != version:
        raise Conflict("Someone else changed this order. Reload it first.")
    if order.status not in allowed_from:
        raise Conflict(f"Cannot {action} an order that is {order.status}.")
    changes = {"status": [order.status, target]}

    if action == "submit":
        if not result.strip():
            raise ValidationError({"result": "Enter the result before submitting."})
        changes["result"] = [order.result, result]
        order.result = result
        order.review_note = ""
    elif action == "reject":
        if not reason.strip():
            raise ValidationError({"reason": "Explain why it is rejected."})
        order.review_note = reason
    elif action == "approve":
        order.approved_by = user
        order.approved_at = timezone.now()

    order.status = target
    order.version += 1
    order.save()
    record(user, f"lab.{action}", order, changes, reason)
    if action == "approve":
        Notification.objects.create(
            patient_id=order.patient_id, message=f"Your report {order.code} is ready to view."
        )
    return order
