from django.db import transaction
from rest_framework import filters, mixins, viewsets

from accounts.models import Role
from accounts.permissions import HasRole
from audit.services import record

from .models import Patient
from .serializers import PatientSerializer

FRONT_DESK = (Role.ADMIN, Role.RECEPTIONIST)
STAFF = FRONT_DESK + (Role.DOCTOR, Role.LAB_TECHNICIAN, Role.PATHOLOGIST)
EVERYONE = STAFF + (Role.PATIENT,)


class PatientViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Medical records are never deleted through the API."""

    serializer_class = PatientSerializer
    permission_classes = [HasRole]
    filter_backends = [filters.SearchFilter]
    search_fields = ["full_name", "phone"]
    role_permissions = {
        "list": EVERYONE,
        "retrieve": EVERYONE,
        "create": FRONT_DESK,
        "update": FRONT_DESK,
        "partial_update": FRONT_DESK,
    }

    def get_queryset(self):
        queryset = Patient.objects.all()
        user = self.request.user
        if user.is_authenticated and user.role == Role.PATIENT:
            # Other patients' records answer 404, so their existence is not revealed.
            queryset = queryset.filter(user=user)
        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        record(self.request.user, "patient.register", serializer.save())

    @transaction.atomic
    def perform_update(self, serializer):
        old = {field: str(getattr(serializer.instance, field)) for field in serializer.validated_data}
        patient = serializer.save()
        changes = {
            field: [value, str(getattr(patient, field))]
            for field, value in old.items() if value != str(getattr(patient, field))
        }
        record(self.request.user, "patient.update", patient, changes)
