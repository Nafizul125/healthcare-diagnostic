from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import BranchListView, LoginView, MeView

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="refresh"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("branches/", BranchListView.as_view(), name="branches"),
]
