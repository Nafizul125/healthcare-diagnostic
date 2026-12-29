from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import LabOrderViewSet, TestTypeListView

router = SimpleRouter()
router.register("lab-orders", LabOrderViewSet, basename="laborder")

urlpatterns = [path("test-types/", TestTypeListView.as_view(), name="test-types"), *router.urls]
