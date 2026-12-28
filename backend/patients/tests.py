from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import Branch, Role, User

from .models import Patient


class PatientApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.branch = Branch.objects.create(name="Test Branch", address="Dhaka", phone="01700000000")
        cls.receptionist = User.objects.create_user("desk", password="x", role=Role.RECEPTIONIST)
        cls.doctor = User.objects.create_user("doc", password="x", role=Role.DOCTOR)
        cls.patient_user = User.objects.create_user("pat", password="x")
        cls.own = cls.make_patient("Own Record", "01711111111", user=cls.patient_user)
        cls.other = cls.make_patient("Other Person", "01722222222")

    @classmethod
    def make_patient(cls, name, phone, **extra):
        return Patient.objects.create(
            full_name=name, phone=phone, date_of_birth="1990-01-01",
            gender="F", registered_branch=cls.branch, **extra,
        )

    def payload(self, **changes):
        data = {
            "full_name": "Rahim Uddin", "phone": "+880 1812-345678", "date_of_birth": "1985-05-05",
            "gender": "M", "registered_branch": self.branch.pk,
        }
        return {**data, **changes}

    def test_anonymous_is_rejected(self):
        self.assertEqual(self.client.get(reverse("patient-list")).status_code, 401)

    def test_receptionist_registers_patient_with_normalized_phone(self):
        self.client.force_authenticate(self.receptionist)
        response = self.client.post(reverse("patient-list"), self.payload())
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["phone"], "01812345678")
        self.assertTrue(response.data["code"].startswith("PT-"))

    def test_duplicate_registration_is_refused(self):
        self.client.force_authenticate(self.receptionist)
        self.client.post(reverse("patient-list"), self.payload())
        response = self.client.post(reverse("patient-list"), self.payload(full_name="  rahim   UDDIN "))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Patient.objects.filter(phone="01812345678").count(), 1)

    def test_doctor_cannot_register(self):
        self.client.force_authenticate(self.doctor)
        self.assertEqual(self.client.post(reverse("patient-list"), self.payload()).status_code, 403)

    def test_patient_sees_only_own_record(self):
        self.client.force_authenticate(self.patient_user)
        response = self.client.get(reverse("patient-list"))
        self.assertEqual([row["id"] for row in response.data["results"]], [self.own.pk])
        url = reverse("patient-detail", args=[self.other.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
