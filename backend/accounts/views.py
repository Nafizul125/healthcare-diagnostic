from rest_framework import generics
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Branch
from .serializers import BranchSerializer, MeSerializer
from .throttles import UsernameRateThrottle


class LoginView(TokenObtainPairView):
    throttle_classes = [ScopedRateThrottle, UsernameRateThrottle]
    throttle_scope = "login"


class MeView(generics.RetrieveAPIView):
    serializer_class = MeSerializer

    def get_object(self):
        return self.request.user


class BranchListView(generics.ListAPIView):
    queryset = Branch.objects.filter(is_active=True)
    serializer_class = BranchSerializer
