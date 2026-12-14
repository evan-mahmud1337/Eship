from django.utils.translation import gettext_lazy as _
from rest_framework import exceptions
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.tenancy.context import set_current_tenant_id


class TenantJWTAuthentication(JWTAuthentication):
    """JWT auth that also pins the request to the user's tenant.

    The tenant always comes from the user row in the database, never from a client
    header or token claim, so a client cannot choose which tenant it acts as.
    """

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if user.tenant_id is None:
            # Platform staff use the Django admin, not the distributor API.
            raise exceptions.AuthenticationFailed(_("This account cannot use the app."), code="no_tenant")
        if not user.tenant.is_active:
            raise exceptions.AuthenticationFailed(_("This distributor account is disabled."), code="tenant_inactive")
        if str(validated_token.get("tenant_id")) != str(user.tenant_id):
            # User was moved to another tenant after the token was issued.
            raise exceptions.AuthenticationFailed(_("Session expired. Please log in again."), code="tenant_mismatch")
        set_current_tenant_id(user.tenant_id)
        return user
