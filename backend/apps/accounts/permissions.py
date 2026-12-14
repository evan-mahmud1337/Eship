"""Role enforcement happens here, on the server. Hiding a screen in the app is UX only."""
from rest_framework.permissions import BasePermission

from .models import MANAGEMENT_ROLES, Role


class IsTenantMember(BasePermission):
    """Default for every endpoint: an authenticated, active user of some distributor."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.tenant_id and user.role)


class HasRole(IsTenantMember):
    """Subclass and set `allowed_roles`, or use `HasRole.of(Role.SR, ...)`."""

    allowed_roles: frozenset = frozenset()

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role in self.allowed_roles

    @classmethod
    def of(cls, *roles):
        return type(f"HasRole_{'_'.join(roles)}", (cls,), {"allowed_roles": frozenset(roles)})


class IsManagement(HasRole):
    """OWNER / ADMIN — office endpoints. An SR token is rejected here."""

    allowed_roles = MANAGEMENT_ROLES


class IsOwner(HasRole):
    allowed_roles = frozenset({Role.OWNER})
