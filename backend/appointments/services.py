"""All appointment state changes live here, each inside one transaction.

Locking order is always session first, then appointment, which avoids deadlocks.
"""
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from audit.services import record

from .models import Appointment, Notification, Session

Status = Appointment.Status
ACTIVE = (Status.BOOKED, Status.CHECKED_IN)

TRANSITIONS = {
    Status.BOOKED: {Status.CHECKED_IN, Status.CANCELLED, Status.NO_SHOW},
    Status.CHECKED_IN: {Status.CANCELLED, Status.NO_SHOW},
    Status.NO_SHOW: {Status.CHECKED_IN},  # a patient who stepped out can come back
}


class Conflict(APIException):
    status_code = 409
    default_detail = "The data changed. Refresh and try again."
    default_code = "conflict"


def _lock_session(session_id):
    session = Session.objects.select_for_update().get(pk=session_id)
    if session.status == Session.Status.CANCELLED:
        raise Conflict("This session has been cancelled.")
    return session


def _require_today(session):
    if session.date != timezone.localdate():
        raise ValidationError("This is only possible on the day of the session.")


@transaction.atomic
def book(*, session_id, patient, slot_time, user):
    session = _lock_session(session_id)
    slots = session.slot_times()
    if slot_time not in slots:
        raise ValidationError({"slot_time": "Not a slot of this session."})
    starts = timezone.make_aware(timezone.datetime.combine(session.date, slot_time))
    if starts <= timezone.now():
        raise ValidationError({"slot_time": "This time has already passed."})
    active = session.appointments.exclude(status=Status.CANCELLED)
    if active.filter(slot_time=slot_time).exists():
        raise Conflict("This slot has just been taken. Choose another one.")
    if active.filter(patient=patient).exists():
        raise Conflict("This patient already has an appointment in this session.")
    try:
        with transaction.atomic():
            appointment = Appointment.objects.create(
                session=session, patient=patient, slot_time=slot_time,
                serial=slots.index(slot_time) + 1, booked_by=user,
            )
            record(user, "appointment.book", appointment)
            return appointment
    except IntegrityError as error:
        raise Conflict("This slot has just been taken. Choose another one.") from error


@transaction.atomic
def change_status(*, appointment, new_status, user):
    session = _lock_session(appointment.session_id)
    current = Appointment.objects.select_for_update().get(pk=appointment.pk)
    if current.status == new_status:
        return current  # repeating a request is harmless
    if new_status not in TRANSITIONS.get(current.status, set()):
        raise Conflict(f"Cannot change from {current.status} to {new_status}.")
    if new_status in (Status.CHECKED_IN, Status.NO_SHOW):
        _require_today(session)
    changes = {"status": [current.status, new_status]}
    current.status = new_status
    current.save(update_fields=["status", "updated_at"])
    record(user, "appointment.status", current, changes)
    return current


@transaction.atomic
def call_next(*, session_id, expected_current_id, user):
    """Finish the current consultation and call the lowest checked-in serial.

    The caller says who it believes is inside, so a double click or two staff
    pressing the button together cannot skip a patient.
    """
    session = _lock_session(session_id)
    _require_today(session)
    current = session.appointments.filter(status=Status.IN_CONSULTATION).first()
    if (current.pk if current else None) != expected_current_id:
        raise Conflict("The queue has already moved. Refresh and try again.")
    if current:
        current.status = Status.COMPLETED
        current.save(update_fields=["status", "updated_at"])
    following = session.appointments.filter(status=Status.CHECKED_IN).order_by("serial").first()
    if following:
        following.status = Status.IN_CONSULTATION
        following.save(update_fields=["status", "updated_at"])
    record(user, "session.call_next", session, {"called_serial": following.serial if following else None})
    return following


def _notify(appointments, message):
    Notification.objects.bulk_create(
        [Notification(patient_id=a.patient_id, message=message) for a in appointments]
    )


@transaction.atomic
def cancel_session(*, session_id, user):
    """Cancel the sitting, its open appointments and tell patients: all or nothing."""
    session = _lock_session(session_id)
    affected = list(session.appointments.filter(status__in=ACTIVE))
    _notify(affected, f"Your appointment with {session.doctor} on {session.date} has been cancelled.")
    session.appointments.filter(status__in=ACTIVE).update(status=Status.CANCELLED, updated_at=timezone.now())
    session.status = Session.Status.CANCELLED
    session.save(update_fields=["status"])
    record(user, "session.cancel", session, {"cancelled_appointments": [a.pk for a in affected]})
    return len(affected)


@transaction.atomic
def set_delay(*, session_id, minutes, user):
    session = _lock_session(session_id)
    if session.delay_minutes == minutes:
        return 0
    changes = {"delay_minutes": [session.delay_minutes, minutes]}
    session.delay_minutes = minutes
    session.save(update_fields=["delay_minutes"])
    record(user, "session.delay", session, changes)
    affected = list(session.appointments.filter(status__in=ACTIVE))
    _notify(affected, f"{session.doctor} is running {minutes} minutes late on {session.date}.")
    return len(affected)
