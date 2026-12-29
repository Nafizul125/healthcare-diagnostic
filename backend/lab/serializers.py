from rest_framework import serializers

from accounts.models import Role

from .models import LabOrder, TestType


class TestTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestType
        fields = ["id", "name", "sample_type", "price"]


class LabOrderSerializer(serializers.ModelSerializer):
    code = serializers.CharField(read_only=True)
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    test_name = serializers.CharField(source="test_type.name", read_only=True)

    class Meta:
        model = LabOrder
        fields = [
            "id", "code", "patient", "patient_name", "test_type", "test_name", "branch", "price",
            "status", "result", "review_note", "version", "approved_at", "created_at",
        ]
        read_only_fields = ["price", "status", "result", "review_note", "version", "approved_at", "created_at"]

    def to_representation(self, order):
        data = super().to_representation(order)
        role = self.context["request"].user.role
        approved = order.status == LabOrder.Status.APPROVED
        # Unapproved results stay inside the lab. The front desk and admin never read results.
        may_read = role in (Role.LAB_TECHNICIAN, Role.PATHOLOGIST) or (
            approved and role in (Role.DOCTOR, Role.PATIENT)
        )
        if not may_read:
            data["result"] = data["review_note"] = None
        return data


class LabActionSerializer(serializers.Serializer):
    version = serializers.IntegerField(min_value=1)
    result = serializers.CharField(required=False, allow_blank=True, max_length=5000)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=255)
