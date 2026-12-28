from rest_framework.routers import SimpleRouter

from .views import AppointmentViewSet, DoctorViewSet, NotificationViewSet, SessionViewSet

router = SimpleRouter()
router.register("doctors", DoctorViewSet, basename="doctor")
router.register("sessions", SessionViewSet, basename="session")
router.register("appointments", AppointmentViewSet, basename="appointment")
router.register("notifications", NotificationViewSet, basename="notification")

urlpatterns = router.urls
