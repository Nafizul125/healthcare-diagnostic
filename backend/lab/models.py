from django.conf import settings
from django.db import models


class TestType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    sample_type = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class LabOrder(models.Model):
    class Status(models.TextChoices):
        ORDERED = "ORDERED"
        SAMPLE_COLLECTED = "SAMPLE_COLLECTED"
        IN_PROGRESS = "IN_PROGRESS"
        AWAITING_APPROVAL = "AWAITING_APPROVAL"
        APPROVED = "APPROVED"
        CANCELLED = "CANCELLED"

    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="lab_orders")
    test_type = models.ForeignKey(TestType, on_delete=models.PROTECT)
    branch = models.ForeignKey("accounts.Branch", on_delete=models.PROTECT)
    price = models.DecimalField(max_digits=8, decimal_places=2)  # price at the time of ordering
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ORDERED, db_index=True)
    result = models.TextField(blank=True)
    review_note = models.CharField(max_length=255, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+"
    )
    approved_at = models.DateTimeField(null=True)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    @property
    def code(self):
        return f"LAB-{self.pk:06d}"
