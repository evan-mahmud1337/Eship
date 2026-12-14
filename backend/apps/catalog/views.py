from rest_framework import mixins, viewsets

from apps.accounts.permissions import IsManagement

from .models import Principal
from .serializers import PrincipalSerializer


class PrincipalViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                       mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """Companies the distributor carries. OWNER/ADMIN only. No delete: deactivate instead.
    (SRs receive companies through sync from S5.)"""

    serializer_class = PrincipalSerializer
    permission_classes = [IsManagement]

    def get_queryset(self):
        return Principal.objects.order_by("name")
