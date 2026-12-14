from rest_framework import mixins, status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .models import User
from .permissions import IsManagement
from .serializers import LoginSerializer, MeSerializer, UserSerializer


class LoginThrottle(AnonRateThrottle):
    rate = "20/min"


class LoginView(APIView):
    """POST {phone, password} → {access, refresh, user}. The app opens the panel for `user.role`."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        s = LoginSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        user = s.validated_data["user"]
        return Response({**s.tokens_for(user), "user": MeSerializer(user).data}, status=status.HTTP_200_OK)


class MeView(APIView):
    def get(self, request):
        return Response(MeSerializer(request.user).data)


class UserViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                  mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """Staff management for the distributor. OWNER/ADMIN only. No delete: deactivate instead."""

    serializer_class = UserSerializer
    permission_classes = [IsManagement]

    def get_queryset(self):
        return User.tenant_objects.order_by("id")
