from functools import wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.utils.translation import gettext as _

from apps.accounts.models import MANAGEMENT_ROLES
from apps.tenancy.context import reset_current_tenant, set_current_tenant_id


def management_view(view):
    """Every web-admin page goes through this: logged in, active OWNER/ADMIN of an active
    distributor. Runs the view inside that distributor's tenant context."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        allowed = (user.is_active and user.tenant_id and user.tenant.is_active
                   and user.role in MANAGEMENT_ROLES)
        if not allowed:
            # Role or tenant changed since login: end the session rather than show a page.
            logout(request)
            messages.error(request, _("You no longer have access to the office panel."))
            return redirect("web:login")
        token = set_current_tenant_id(user.tenant_id)
        try:
            return view(request, *args, **kwargs)
        finally:
            reset_current_tenant(token)

    wrapper.management_protected = True
    return wrapper
