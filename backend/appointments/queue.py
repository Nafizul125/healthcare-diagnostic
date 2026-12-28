from datetime import timedelta

from django.utils import timezone

from .models import Appointment

Status = Appointment.Status


def snapshot(session, user):
    """Live queue without names, so it is safe to show to any signed-in user."""
    rows = list(session.appointments.exclude(status=Status.CANCELLED).select_related("patient").order_by("serial"))
    current = next((a for a in rows if a.status == Status.IN_CONSULTATION), None)
    waiting = [a for a in rows if a.status == Status.CHECKED_IN]
    mine = None
    own = next((a for a in rows if a.patient.user_id == user.pk), None)
    if own:
        ahead = 0
        if own.status in (Status.BOOKED, Status.CHECKED_IN):
            ahead = sum(1 for a in waiting if a.serial < own.serial) + (1 if current else 0)
        base = max(timezone.now(), session.starts_at() + timedelta(minutes=session.delay_minutes))
        mine = {
            "appointment_id": own.pk,
            "serial": own.serial,
            "status": own.status,
            "patients_ahead": ahead,
            "expected_at": timezone.localtime(base + timedelta(minutes=ahead * session.slot_minutes)),
        }
    return {
        "session": session.pk,
        "status": session.status,
        "delay_minutes": session.delay_minutes,
        "now_serving": current.serial if current else None,
        "current_appointment_id": current.pk if current else None,
        "waiting_serials": [a.serial for a in waiting],
        "mine": mine,
    }
