from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class Branch(models.Model):
    name = models.CharField(max_length=100, unique=True)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "branches"

    def __str__(self):
        return self.name


class Role(models.TextChoices):
    ADMIN = "ADMIN", "Administrator"
    RECEPTIONIST = "RECEPTIONIST", "Receptionist"
    DOCTOR = "DOCTOR", "Doctor"
    LAB_TECHNICIAN = "LAB_TECHNICIAN", "Lab technician"
    PATHOLOGIST = "PATHOLOGIST", "Pathologist"
    PATIENT = "PATIENT", "Patient"


class AdminAwareUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra):
        extra.setdefault("role", Role.ADMIN)
        return super().create_superuser(username, email, password, **extra)


class User(AbstractUser):
    # Least privilege: a user created without a role is only a patient.
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.PATIENT)
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="users")
    phone = models.CharField(max_length=20, blank=True)

    objects = AdminAwareUserManager()
