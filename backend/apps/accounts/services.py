"""Staff-management rules, shared by the REST API and the web admin so both enforce the same thing."""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import Role, User
from .phone import normalize_bd_phone


# Display order in pickers: the common case first, owner last.
ROLE_ORDER = [Role.SR, Role.DELIVERY, Role.ADMIN, Role.ACCOUNTANT, Role.OWNER]


def assignable_roles(actor):
    """Roles `actor` may give to someone. Only the owner can make another owner."""
    return [r for r in ROLE_ORDER if r != Role.OWNER or actor.role == Role.OWNER]


def clean_staff_phone(raw, exclude_pk=None):
    phone = normalize_bd_phone(raw)
    qs = User.objects.filter(phone=phone)  # global: one phone = one login
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    if qs.exists():
        raise ValidationError(_("This mobile number is already registered."))
    return phone


def check_role_change(actor, target, new_role):
    """target is None when creating."""
    if new_role not in assignable_roles(actor):
        raise ValidationError(_("Only the owner can assign the owner role."))
    if target is not None and target.pk == actor.pk and new_role != target.role:
        raise ValidationError(_("You cannot change your own role."))


def check_can_edit(actor, target):
    if target.tenant_id != actor.tenant_id:  # defence in depth; querysets are already scoped
        raise ValidationError(_("Not found."))
    if target.role == Role.OWNER and actor.role != Role.OWNER:
        raise ValidationError(_("Only the owner can change the owner's account."))


def check_set_active(actor, target, active):
    check_can_edit(actor, target)
    if target.pk == actor.pk and not active:
        raise ValidationError(_("You cannot deactivate your own account."))
