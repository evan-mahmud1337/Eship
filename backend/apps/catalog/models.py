from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.tenancy.models import TenantScopedModel


class Principal(TenantScopedModel):
    """A company (কোম্পানি) whose products the distributor carries. Stock and dues are
    kept separately per principal.

    Never deleted: stock, invoices and ledgers will point at it. Deactivate instead.
    """

    name = models.CharField(_("name"), max_length=150)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("company")
        verbose_name_plural = _("companies")
        constraints = [
            # utf8mb4_unicode_ci compares case-insensitively, so "ACI" and "aci" clash here too.
            # (No expression index: MariaDB, common on cPanel, doesn't support them.)
            models.UniqueConstraint(fields=["tenant", "name"], name="principal_name_unique_per_tenant"),
        ]

    def __str__(self):
        return self.name
