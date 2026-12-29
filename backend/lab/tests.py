from django.db import DatabaseError, transaction
from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import Branch, Role, User
from audit.models import AuditLog
from patients.models import Patient

from .models import LabOrder, TestType


class LabWorkflowTests(APITestCase):
    def setUp(self):
        branch = Branch.objects.create(name="Test Branch", address="Dhaka", phone="01700000000")
        self.users = {
            role: User.objects.create_user(role.lower(), password="x", role=role) for role in Role.values
        }
        patient = Patient.objects.create(
            full_name="Test Patient", phone="01711111111", date_of_birth="1990-01-01",
            gender="F", registered_branch=branch, user=self.users[Role.PATIENT],
        )
        test_type = TestType.objects.create(name="CBC", sample_type="Blood", price=400)
        self.order = LabOrder.objects.create(patient=patient, test_type=test_type, branch=branch, price=400)

    def step(self, role, name, **body):
        self.client.force_authenticate(self.users[role])
        self.order.refresh_from_db()
        body.setdefault("version", self.order.version)
        return self.client.post(reverse(f"laborder-{name}", args=[self.order.pk]), body)

    def read(self, role):
        self.client.force_authenticate(self.users[role])
        return self.client.get(reverse("laborder-detail", args=[self.order.pk])).data

    def to_awaiting_approval(self):
        self.step(Role.LAB_TECHNICIAN, "collect")
        self.step(Role.LAB_TECHNICIAN, "start")
        return self.step(Role.LAB_TECHNICIAN, "submit", result="Hb 13.5 g/dL")

    def test_result_is_visible_to_patient_only_after_approval(self):
        self.assertEqual(self.to_awaiting_approval().status_code, 200)
        self.assertIsNone(self.read(Role.PATIENT)["result"])
        self.assertEqual(self.step(Role.PATHOLOGIST, "approve").status_code, 200)
        self.assertEqual(self.read(Role.PATIENT)["result"], "Hb 13.5 g/dL")
        self.assertIsNone(self.read(Role.RECEPTIONIST)["result"])

    def test_technician_cannot_approve(self):
        self.to_awaiting_approval()
        self.assertEqual(self.step(Role.LAB_TECHNICIAN, "approve").status_code, 403)

    def test_steps_cannot_be_skipped(self):
        self.assertEqual(self.step(Role.PATHOLOGIST, "approve").status_code, 409)

    def test_stale_version_is_refused(self):
        self.step(Role.LAB_TECHNICIAN, "collect")
        self.assertEqual(self.step(Role.LAB_TECHNICIAN, "start", version=1).status_code, 409)

    def test_approved_report_cannot_change(self):
        self.to_awaiting_approval()
        self.step(Role.PATHOLOGIST, "approve")
        self.assertEqual(self.step(Role.LAB_TECHNICIAN, "submit", result="changed").status_code, 409)

    def test_audit_history_cannot_be_rewritten(self):
        self.step(Role.LAB_TECHNICIAN, "collect")
        entry = AuditLog.objects.get(action="lab.collect")
        with self.assertRaises(DatabaseError), transaction.atomic():
            AuditLog.objects.filter(pk=entry.pk).update(action="x")
        with self.assertRaises(DatabaseError), transaction.atomic():
            entry.delete()
