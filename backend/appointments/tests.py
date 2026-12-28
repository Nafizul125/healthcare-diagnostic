import threading
from datetime import time, timedelta

from django.db import connection
from django.test import TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import Branch, Role, User
from patients.models import Patient

from . import services
from .models import Appointment, Doctor, Notification, Session


def build_world(day):
    branch = Branch.objects.create(name="Test Branch", address="Dhaka", phone="01700000000")
    desk = User.objects.create_user("desk", password="x", role=Role.RECEPTIONIST)
    doctor = Doctor.objects.create(
        user=User.objects.create_user("doc", password="x", role=Role.DOCTOR),
        specialization="Medicine", consultation_fee=500,
    )
    session = Session.objects.create(
        doctor=doctor, branch=branch, date=day, start_time=time(9), end_time=time(10), slot_minutes=15
    )
    patients = [
        Patient.objects.create(
            full_name=f"Patient {n}", phone=f"0171111111{n}", date_of_birth="1990-01-01",
            gender="F", registered_branch=branch,
        )
        for n in range(3)
    ]
    return desk, session, patients


class BookingTests(APITestCase):
    def setUp(self):
        self.desk, self.session, self.patients = build_world(timezone.localdate() + timedelta(days=1))
        self.client.force_authenticate(self.desk)

    def book(self, patient, at="09:15"):
        return self.client.post(
            reverse("appointment-list"), {"session": self.session.pk, "patient": patient.pk, "slot_time": at}
        )

    def test_serial_follows_slot_order(self):
        response = self.book(self.patients[0])
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["serial"], 2)

    def test_taken_slot_returns_conflict(self):
        self.book(self.patients[0])
        self.assertEqual(self.book(self.patients[1]).status_code, 409)

    def test_cancelled_slot_can_be_booked_again(self):
        first = self.book(self.patients[0]).data["id"]
        self.client.post(reverse("appointment-cancel", args=[first]))
        self.assertEqual(self.book(self.patients[1]).status_code, 201)

    def test_time_outside_the_session_is_rejected(self):
        self.assertEqual(self.book(self.patients[0], "11:00").status_code, 400)

    def test_cancelling_a_session_cancels_and_notifies(self):
        self.book(self.patients[0])
        response = self.client.post(reverse("session-cancel", args=[self.session.pk]))
        self.assertEqual(response.data["notified_patients"], 1)
        self.assertEqual(Appointment.objects.get().status, "CANCELLED")
        self.assertEqual(Notification.objects.count(), 1)
        self.assertEqual(self.book(self.patients[1]).status_code, 409)


class QueueTests(APITestCase):
    def setUp(self):
        self.desk, self.session, patients = build_world(timezone.localdate())
        self.rows = [
            Appointment.objects.create(
                session=self.session, patient=p, serial=n, slot_time=time(9, 15 * (n - 1)), booked_by=self.desk
            )
            for n, p in enumerate(patients, start=1)
        ]
        self.client.force_authenticate(self.desk)
        for row in self.rows[:2]:
            self.client.post(reverse("appointment-check-in", args=[row.pk]))

    def call_next(self, current):
        return self.client.post(
            reverse("session-call-next", args=[self.session.pk]),
            {"current_appointment_id": current}, format="json",
        )

    def test_calls_patients_in_serial_order(self):
        self.assertEqual(self.call_next(None).data["now_serving"], 1)
        self.assertEqual(self.call_next(self.rows[0].pk).data["now_serving"], 2)

    def test_double_click_does_not_skip_a_patient(self):
        self.call_next(None)
        self.assertEqual(self.call_next(None).status_code, 409)
        self.rows[1].refresh_from_db()
        self.assertEqual(self.rows[1].status, "CHECKED_IN")

    def test_patient_sees_position_but_no_names(self):
        user = User.objects.create_user("pat", password="x")
        Patient.objects.filter(pk=self.rows[1].patient_id).update(user=user)
        self.call_next(None)
        self.client.force_authenticate(user)
        data = self.client.get(reverse("session-queue", args=[self.session.pk])).data
        self.assertEqual(data["mine"]["patients_ahead"], 1)
        self.assertNotIn("Patient", str(data))


class ConcurrentBookingTests(TransactionTestCase):
    """Real threads and real database connections compete for one slot."""

    def test_only_one_of_two_simultaneous_bookings_wins(self):
        desk, session, patients = build_world(timezone.localdate() + timedelta(days=1))
        barrier = threading.Barrier(2)
        results = []

        def attempt(patient):
            try:
                barrier.wait()
                services.book(session_id=session.pk, patient=patient, slot_time=time(9), user=desk)
                results.append("booked")
            except services.Conflict:
                results.append("conflict")
            finally:
                connection.close()

        threads = [threading.Thread(target=attempt, args=(p,)) for p in patients[:2]]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(sorted(results), ["booked", "conflict"])
        self.assertEqual(Appointment.objects.count(), 1)
