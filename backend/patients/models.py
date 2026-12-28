from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class Patient(models.Model):
    """One record per person, shared by every branch."""

    class Gender(models.TextChoices):
        FEMALE = "F", "Female"
        MALE = "M", "Male"
        OTHER = "O", "Other"

    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=11, db_index=True)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=Gender.choices)
    address = models.CharField(max_length=255, blank=True)
    registered_branch = models.ForeignKey("accounts.Branch", on_delete=models.PROTECT)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="patient"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-id"]
        constraints = [
            # Family members may share a phone, so identity is name + phone + birth date.
            models.UniqueConstraint(
                Lower("full_name"), "phone", "date_of_birth", name="unique_patient_identity"
            )
        ]

    @property
    def code(self):
        return f"PT-{self.pk:06d}"

    def __str__(self):
        return f"{self.code} {self.full_name}"
