from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.tenancy.models import Tenant, TenantScopedManager

from .phone import normalize_bd_phone


class Role(models.TextChoices):
    OWNER = "OWNER", _("Owner")
    ADMIN = "ADMIN", _("Admin")
    SR = "SR", _("SR")
    DELIVERY = "DELIVERY", _("Delivery")
    ACCOUNTANT = "ACCOUNTANT", _("Accountant")


# Roles that run the business and may use office/admin endpoints.
MANAGEMENT_ROLES = frozenset({Role.OWNER, Role.ADMIN})


class UserManager(BaseUserManager):
    """Unscoped manager used by authentication (login happens before the tenant is known).
    API views listing users must use `User.tenant_objects` instead."""

    use_in_migrations = True

    def create_user(self, phone, password=None, **extra):
        phone = normalize_bd_phone(phone)
        if not extra.get("is_superuser") and not (extra.get("tenant") or extra.get("tenant_id")):
            raise ValidationError(_("A user must belong to a distributor."))
        user = self.model(phone=phone, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra):
        """Platform staff (us), not a distributor user: no tenant, no role."""
        extra.update(is_staff=True, is_superuser=True, tenant=None, role="")
        return self.create_user(phone, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    # One phone number = one login = one distributor. Login resolves TENANT + ROLE.
    phone = models.CharField(_("mobile number"), max_length=14, unique=True)
    name = models.CharField(_("name"), max_length=150, blank=True)
    tenant = models.ForeignKey(
        Tenant, on_delete=models.PROTECT, null=True, blank=True, related_name="users",
        help_text="Empty only for platform staff (superusers).",
    )
    role = models.CharField(_("role"), max_length=16, choices=Role.choices, blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    objects = UserManager()
    tenant_objects = TenantScopedManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")
        constraints = [
            # A distributor user always has both a tenant and a role; staff have neither.
            models.CheckConstraint(
                name="user_tenant_role_consistent",
                condition=(
                    models.Q(tenant__isnull=False, is_superuser=False) & ~models.Q(role="")
                ) | models.Q(tenant__isnull=True, is_superuser=True, role=""),
            ),
        ]

    def __str__(self):
        return f"{self.name or self.phone} ({self.role or 'staff'})"

    def clean(self):
        super().clean()
        self.phone = normalize_bd_phone(self.phone)

    @property
    def phone_local(self) -> str:
        """+8801712345678 → 01712345678, the way people write it."""
        return "0" + self.phone[4:] if self.phone.startswith("+880") else self.phone

    @property
    def is_management(self) -> bool:
        return self.role in MANAGEMENT_ROLES
