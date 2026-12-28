from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Role, User


class AuthTests(APITestCase):
    def setUp(self):
        cache.clear()  # login throttle counters live in the cache

    def test_login_then_read_own_profile(self):
        User.objects.create_user("desk", password="Str0ng-pass!", role=Role.RECEPTIONIST)
        token = self.client.post(reverse("login"), {"username": "desk", "password": "Str0ng-pass!"}).data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.client.get(reverse("me")).data["role"], Role.RECEPTIONIST)

    def test_repeated_failed_logins_are_throttled(self):
        codes = [
            self.client.post(reverse("login"), {"username": "a", "password": "b"}).status_code
            for _ in range(11)
        ]
        self.assertEqual(codes[-1], 429)

    def test_superuser_gets_admin_role(self):
        self.assertEqual(User.objects.create_superuser("root", password="x").role, Role.ADMIN)
