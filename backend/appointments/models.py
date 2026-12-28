from datetime import datetime, timedelta

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Doctor(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="doctor")
    specialization = models.CharField(max_length=100)
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2)

    def __str__(self):
        return f"Dr. {self.user.get_full_name() or self.user.username}"


class Session(models.Model):
    """One sitting of a doctor at a branch on a given date."""

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED"
        CANCELLED = "CANCELLED"

    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT, related_name="sessions")
    branch = models.ForeignKey("accounts.Branch", on_delete=models.PROTECT)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_minutes = models.PositiveSmallIntegerField(default=15)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SCHEDULED)
    delay_minutes = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["date", "start_time"]
        constraints = [
            models.UniqueConstraint(fields=["doctor", "date", "start_time"], name="unique_doctor_sitting"),
            models.CheckConstraint(condition=Q(end_time__gt=models.F("start_time")), name="session_ends_after_start"),
            models.CheckConstraint(condition=Q(slot_minutes__gte=5), name="slot_at_least_5_minutes"),
        ]

    def starts_at(self):
        return timezone.make_aware(datetime.combine(self.date, self.start_time))

    def slot_times(self):
        current = datetime.combine(self.date, self.start_time)
        end = datetime.combine(self.date, self.end_time)
        step = timedelta(minutes=self.slot_minutes)
        times = []
        while current + step <= end:
            times.append(current.time())
            current += step
        return times


class Appointment(models.Model):
    class Status(models.TextChoices):
        BOOKED = "BOOKED"
        CHECKED_IN = "CHECKED_IN"
        IN_CONSULTATION = "IN_CONSULTATION"
        COMPLETED = "COMPLETED"
        CANCELLED = "CANCELLED"
        NO_SHOW = "NO_SHOW"

    session = models.ForeignKey(Session, on_delete=models.PROTECT, related_name="appointments")
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="appointments")
    slot_time = models.TimeField()
    serial = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.BOOKED)
    booked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["session", "serial"]
        # The database is the last line of defence against races.
        constraints = [
            models.UniqueConstraint(
                fields=["session", "slot_time"], condition=~Q(status="CANCELLED"), name="unique_active_slot"
            ),
            models.UniqueConstraint(
                fields=["session", "patient"], condition=~Q(status="CANCELLED"), name="unique_active_patient"
            ),
            models.UniqueConstraint(
                fields=["session"], condition=Q(status="IN_CONSULTATION"), name="one_in_consultation"
            ),
        ]


class Notification(models.Model):
    """Outbox for patient messages. Delivery (SMS/email) is simulated."""

    patient = models.ForeignKey("patients.Patient", on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
