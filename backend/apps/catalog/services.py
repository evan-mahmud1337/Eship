"""Company (principal) rules, shared by the REST API and the web admin."""
import re

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from .models import Principal


def clean_principal_name(raw, exclude_pk=None):
    """Trims and collapses spaces; refuses a name this distributor already uses (any case)."""
    name = re.sub(r"\s+", " ", (raw or "")).strip()
    if not name:
        raise ValidationError(_("Enter the company name."))
    qs = Principal.objects.filter(name__iexact=name)  # scoped to the current tenant
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    if qs.exists():
        raise ValidationError(_("A company with this name already exists."))
    return name


@transaction.atomic
def save_principal(*, name, is_active=True, instance=None):
    if instance is None:
        instance = Principal()
    instance.name = clean_principal_name(name, exclude_pk=instance.pk)
    instance.is_active = is_active
    instance.save()
    return instance
