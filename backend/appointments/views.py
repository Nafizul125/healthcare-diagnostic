from django.utils.dateparse import parse_date
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.models import Role
from accounts.permissions import HasRole
from patients.views import EVERYONE, FRONT_DESK

from . import queue, services
from .models import Appointment, Doctor, Notification, Session
from .serializers import (
    AppointmentSerializer, CallNextSerializer, DelaySerializer,
    DoctorSerializer, NotificationSerializer, SessionSerializer,
)

Status = Appointment.Status
QUEUE_MANAGERS = FRONT_DESK + (Role.DOCTOR,)


class DoctorViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = Doctor.objects.select_related("user").order_by("id")
    serializer_class = DoctorSerializer
    permission_classes = [HasRole]
    role_permissions = {"list": EVERYONE, "create": (Role.ADMIN,)}


class SessionViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet
):
    serializer_class = SessionSerializer
    permission_classes = [HasRole]
    role_permissions = {
        "list": EVERYONE, "retrieve": EVERYONE, "slots": EVERYONE, "queue": EVERYONE,
        "create": FRONT_DESK, "call_next": QUEUE_MANAGERS,
        "cancel": QUEUE_MANAGERS, "delay": QUEUE_MANAGERS,
    }

    def get_queryset(self):
        sessions = Session.objects.select_related("doctor__user", "branch")
        params = self.request.query_params
        for field in ("doctor", "branch"):
            if value := params.get(field):
                if not value.isdigit():
                    raise ValidationError({field: "Must be a number."})
                sessions = sessions.filter(**{f"{field}_id": value})
        if value := params.get("date"):
            try:
                day = parse_date(value)
            except ValueError:
                day = None
            if not day:
                raise ValidationError({"date": "Use YYYY-MM-DD."})
            sessions = sessions.filter(date=day)
        return sessions

    def _managed_session(self):
        session = self.get_object()
        user = self.request.user
        if user.role == Role.DOCTOR and session.doctor.user_id != user.pk:
            raise PermissionDenied("Doctors can manage only their own sessions.")
        return session

    @action(detail=True)
    def slots(self, request, pk=None):
        session = self.get_object()
        taken = set(
            session.appointments.exclude(status=Status.CANCELLED).values_list("slot_time", flat=True)
        )
        return Response([
            {"time": t.strftime("%H:%M"), "serial": number, "available": t not in taken}
            for number, t in enumerate(session.slot_times(), start=1)
        ])

    @action(detail=True)
    def queue(self, request, pk=None):
        return Response(queue.snapshot(self.get_object(), request.user))

    @extend_schema(request=CallNextSerializer)
    @action(detail=True, methods=["post"], url_path="call-next")
    def call_next(self, request, pk=None):
        session = self._managed_session()
        body = CallNextSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        services.call_next(
            session_id=session.pk, expected_current_id=body.validated_data["current_appointment_id"],
            user=request.user,
        )
        return Response(queue.snapshot(session, request.user))

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        count = services.cancel_session(session_id=self._managed_session().pk, user=request.user)
        return Response({"notified_patients": count})

    @extend_schema(request=DelaySerializer)
    @action(detail=True, methods=["post"])
    def delay(self, request, pk=None):
        session = self._managed_session()
        body = DelaySerializer(data=request.data)
        body.is_valid(raise_exception=True)
        count = services.set_delay(session_id=session.pk, minutes=body.validated_data["minutes"], user=request.user)
        return Response({"notified_patients": count})


class AppointmentViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet
):
    serializer_class = AppointmentSerializer
    permission_classes = [HasRole]
    role_permissions = {
        "list": QUEUE_MANAGERS + (Role.PATIENT,),
        "retrieve": QUEUE_MANAGERS + (Role.PATIENT,),
        "create": FRONT_DESK + (Role.PATIENT,),
        "cancel": FRONT_DESK + (Role.PATIENT,),
        "check_in": FRONT_DESK,
        "no_show": FRONT_DESK,
    }

    def get_queryset(self):
        rows = Appointment.objects.select_related("patient", "session__doctor__user").order_by(
            "session__date", "session", "serial"
        )
        user = self.request.user
        if not user.is_authenticated:
            return rows.none()
        if user.role == Role.PATIENT:
            rows = rows.filter(patient__user=user)
        elif user.role == Role.DOCTOR:
            rows = rows.filter(session__doctor__user=user)
        if value := self.request.query_params.get("session"):
            if not value.isdigit():
                raise ValidationError({"session": "Must be a number."})
            rows = rows.filter(session_id=value)
        return rows

    def perform_create(self, serializer):
        data = serializer.validated_data
        serializer.instance = services.book(
            session_id=data["session"].pk, patient=data["patient"],
            slot_time=data["slot_time"], user=self.request.user,
        )

    def _move(self, new_status):
        appointment = self.get_object()
        services.change_status(appointment=appointment, new_status=new_status, user=self.request.user)
        appointment.refresh_from_db()
        return Response(self.get_serializer(appointment).data)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        appointment = self.get_object()
        if request.user.role == Role.PATIENT and appointment.status not in (Status.BOOKED, Status.CANCELLED):
            raise PermissionDenied("Please ask the front desk to cancel after check-in.")
        return self._move(Status.CANCELLED)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"], url_path="check-in")
    def check_in(self, request, pk=None):
        return self._move(Status.CHECKED_IN)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"], url_path="no-show")
    def no_show(self, request, pk=None):
        return self._move(Status.NO_SHOW)


class NotificationViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [HasRole]
    role_permissions = {"list": FRONT_DESK + (Role.PATIENT,)}

    def get_queryset(self):
        rows = Notification.objects.all()
        user = self.request.user
        if not user.is_authenticated:
            return rows.none()
        return rows.filter(patient__user=user) if user.role == Role.PATIENT else rows
