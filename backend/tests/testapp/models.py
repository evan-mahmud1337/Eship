"""A minimal tenant-scoped model, used only to test the tenancy base classes."""
from django.db import models

from apps.tenancy.models import TenantScopedModel


class Widget(TenantScopedModel):
    name = models.CharField(max_length=50)
