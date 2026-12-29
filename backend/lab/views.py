from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import generics, mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.models import Role
from accounts.permissions import HasRole
from audit.services import record
from patients.views import EVERYONE, FRONT_DESK

from . import services
from .models import LabOrder, TestType
from .serializers import LabActionSerializer, LabOrderSerializer, TestTypeSerializer


class TestTypeListView(generics.ListAPIView):
    queryset = TestType.objects.all()
    serializer_class = TestTypeSerializer


class LabOrderViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet
):
    serializer_class = LabOrderSerializer
    permission_classes = [HasRole]
    role_permissions = {
        "list": EVERYONE,
        "retrieve": EVERYONE,
        "create": FRONT_DESK + (Role.DOCTOR,),
        # Each step checks its own role in services.perform.
        **{name: EVERYONE for name in services.ACTIONS},
    }

    def get_queryset(self):
        rows = LabOrder.objects.select_related("patient", "test_type")
        user = self.request.user
        if not user.is_authenticated:
            return rows.none()
        if user.role == Role.PATIENT:
            rows = rows.filter(patient__user=user)
        if status := self.request.query_params.get("status"):
            rows = rows.filter(status=status)
        return rows

    @transaction.atomic
    def perform_create(self, serializer):
        order = serializer.save(price=serializer.validated_data["test_type"].price)
        record(self.request.user, "lab.order", order)

    def _perform(self, name):
        order = self.get_object()
        body = LabActionSerializer(data=self.request.data)
        body.is_valid(raise_exception=True)
        order = services.perform(order_id=order.pk, action=name, user=self.request.user, **body.validated_data)
        return Response(self.get_serializer(order).data)

    @extend_schema(request=LabActionSerializer)
    @action(detail=True, methods=["post"])
    def collect(self, request, pk=None):
        return self._perform("collect")

    @extend_schema(request=LabActionSerializer)
    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        return self._perform("start")

    @extend_schema(request=LabActionSerializer)
    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        return self._perform("submit")

    @extend_schema(request=LabActionSerializer)
    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._perform("approve")

    @extend_schema(request=LabActionSerializer)
    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._perform("reject")

    @extend_schema(request=LabActionSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._perform("cancel")
