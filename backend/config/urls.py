from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import SimpleRouter

from audit.views import AuditLogViewSet

from .views import dashboard, health

audit_router = SimpleRouter()
audit_router.register("audit-logs", AuditLogViewSet, basename="auditlog")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("api/", include(audit_router.urls)),
    path("api/health/", health, name="health"),
    path("api/dashboard/", dashboard, name="dashboard"),
    path("api/", include("lab.urls")),
    path("api/", include("accounts.urls")),
    path("api/", include("patients.urls")),
    path("api/", include("appointments.urls")),
]
