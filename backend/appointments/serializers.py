from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from accounts.models import Role
from patients.models import Patient

from .models import Appointment, Doctor, Notification, Session


class DoctorSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="__str__", read_only=True)

    class Meta:
        model = Doctor
        fields = ["id", "user", "name", "specialization", "consultation_fee"]

    def validate_user(self, user):
        if user.role != Role.DOCTOR:
            raise serializers.ValidationError("This user is not a doctor.")
        return user


class SessionSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.__str__", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True)

    class Meta:
        model = Session
        fields = [
            "id", "doctor", "doctor_name", "branch", "branch_name", "date",
            "start_time", "end_time", "slot_minutes", "status", "delay_minutes",
        ]
        read_only_fields = ["status", "delay_minutes"]
        validators = []

    def validate_slot_minutes(self, value):
        if not 5 <= value <= 120:
            raise serializers.ValidationError("Use a value from 5 to 120.")
        return value

    def validate(self, data):
        if data["end_time"] <= data["start_time"]:
            raise serializers.ValidationError("End time must be after start time.")
        if data["date"] < timezone.localdate():
            raise serializers.ValidationError("Date cannot be in the past.")
        return data

    @transaction.atomic
    def create(self, data):
        # Lock the doctor so two overlapping sittings cannot be created at once.
        Doctor.objects.select_for_update().get(pk=data["doctor"].pk)
        overlap = Session.objects.filter(
            doctor=data["doctor"], date=data["date"], status=Session.Status.SCHEDULED,
            start_time__lt=data["end_time"], end_time__gt=data["start_time"],
        )
        if overlap.exists():
            raise serializers.ValidationError("The doctor already has a session at this time.")
        try:
            with transaction.atomic():
                return super().create(data)
        except IntegrityError as error:
            raise serializers.ValidationError("A session with this start time already exists.") from error


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    date = serializers.DateField(source="session.date", read_only=True)
    doctor_name = serializers.CharField(source="session.doctor.__str__", read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id", "session", "patient", "patient_name", "doctor_name",
            "date", "slot_time", "serial", "status",
        ]
        read_only_fields = ["serial", "status"]
        validators = []  # enforced under a lock in services.book

    def validate_patient(self, patient: Patient):
        user = self.context["request"].user
        if user.role == Role.PATIENT and patient.user_id != user.pk:
            raise serializers.ValidationError("You can only book for yourself.")
        return patient


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "patient", "message", "created_at"]


class CallNextSerializer(serializers.Serializer):
    current_appointment_id = serializers.IntegerField(allow_null=True)


class DelaySerializer(serializers.Serializer):
    minutes = serializers.IntegerField(min_value=0, max_value=480)
