from django.db import models
from django.utils.translation import gettext_lazy as _

from .context import NoTenantContext, get_current_tenant_id


class Tenant(models.Model):
    """A distributor business (পরিবেশক). Owns all of its data."""

    name = models.CharField(_("name"), max_length=200)
    is_active = models.BooleanField(_("active"), default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("distributor")
        verbose_name_plural = _("distributors")

    def __str__(self):
        return self.name


class TenantScopedQuerySet(models.QuerySet):
    def for_tenant(self, tenant):
        return self.filter(tenant_id=getattr(tenant, "pk", tenant))


class TenantScopedManager(models.Manager.from_queryset(TenantScopedQuerySet)):
    """Default manager for tenant data: filters to the current tenant, and
    refuses to run at all when no tenant is in context (fail closed).

    Use `Model.all_tenants` only in platform-level code (Django admin for staff,
    migrations, cross-tenant maintenance) — never in API views.
    """

    def get_queryset(self):
        tenant_id = get_current_tenant_id()
        if tenant_id is None:
            raise NoTenantContext(
                f"{self.model.__name__}.objects used without a tenant in context; "
                "authenticate the request or wrap the code in tenant_context()."
            )
        return super().get_queryset().filter(tenant_id=tenant_id)


class TenantScopedModel(models.Model):
    """Base for every tenant-owned row: carries `tenant` and is scoped by default."""

    tenant = models.ForeignKey(Tenant, on_delete=models.PROTECT, related_name="+", editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)  # delta-sync cursor

    objects = TenantScopedManager()
    all_tenants = models.Manager()

    class Meta:
        abstract = True
        # Related-object access and admin internals use the unscoped manager;
        # the FK chain itself already pins those rows to one tenant.
        base_manager_name = "all_tenants"

    def save(self, *args, **kwargs):
        current = get_current_tenant_id()
        if self.tenant_id is None:
            if current is None:
                raise NoTenantContext(f"Cannot save {type(self).__name__} without a tenant.")
            self.tenant_id = current
        elif current is not None and self.tenant_id != current:
            raise PermissionError(
                f"Refusing to write {type(self).__name__} of tenant {self.tenant_id} "
                f"while acting as tenant {current}."
            )
        super().save(*args, **kwargs)
