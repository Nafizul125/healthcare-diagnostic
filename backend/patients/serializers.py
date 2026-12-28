import re

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from .models import Patient

DUPLICATE_MESSAGE = "This patient is already registered. Search by phone number instead."


class PatientSerializer(serializers.ModelSerializer):
    code = serializers.CharField(read_only=True)
    phone = serializers.CharField(max_length=20)

    class Meta:
        model = Patient
        fields = [
            "id", "code", "full_name", "phone", "date_of_birth",
            "gender", "address", "registered_branch", "created_at",
        ]
        read_only_fields = ["created_at"]
        # Uniqueness is enforced by the database, which is safe under concurrency.
        validators = []

    def validate_full_name(self, value):
        return " ".join(value.split())

    def validate_phone(self, value):
        digits = re.sub(r"[\s-]", "", value)
        digits = re.sub(r"^\+?88", "", digits)
        if not re.fullmatch(r"01[3-9]\d{8}", digits):
            raise serializers.ValidationError("Enter a valid Bangladeshi mobile number.")
        return digits

    def validate_date_of_birth(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        return value

    def create(self, validated_data):
        return self._save_unique(super().create, validated_data)

    def update(self, instance, validated_data):
        return self._save_unique(super().update, instance, validated_data)

    def _save_unique(self, save, *args):
        try:
            with transaction.atomic():
                return save(*args)
        except IntegrityError as error:
            if "unique_patient_identity" not in str(error):
                raise
            raise serializers.ValidationError({"non_field_errors": [DUPLICATE_MESSAGE]}) from error
