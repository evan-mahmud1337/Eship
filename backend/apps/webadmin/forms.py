from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.accounts import services
from apps.catalog import services as catalog_services
from apps.accounts.models import MANAGEMENT_ROLES, User


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label=_("Mobile number"), max_length=20,
        widget=forms.TextInput(attrs={"autofocus": True, "inputmode": "tel", "autocomplete": "username",
                                      "placeholder": "01XXXXXXXXX"}),
    )
    error_messages = {
        "invalid_login": _("Incorrect mobile number or password."),
        "inactive": _("This account is disabled."),
    }

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.tenant_id or not user.tenant.is_active:
            raise ValidationError(_("This account cannot use the office panel."), code="no_tenant")
        if user.role not in MANAGEMENT_ROLES:
            raise ValidationError(_("SRs and delivery staff use the mobile app, not the office panel."),
                                  code="not_management")


class StaffForm(forms.Form):
    name = forms.CharField(label=_("Name"), max_length=150)
    phone = forms.CharField(label=_("Mobile number"), max_length=20,
                            widget=forms.TextInput(attrs={"inputmode": "tel", "placeholder": "01XXXXXXXXX"}))
    role = forms.ChoiceField(label=_("Role"))
    password = forms.CharField(label=_("Password"), widget=forms.PasswordInput(render_value=False,
                                                                                attrs={"autocomplete": "new-password"}))

    def __init__(self, *args, actor, instance=None, **kwargs):
        self.actor, self.instance = actor, instance
        if instance is not None:
            kwargs.setdefault("initial", {"name": instance.name, "phone": instance.phone_local,
                                          "role": instance.role})
        super().__init__(*args, **kwargs)
        self.fields["role"].choices = [(r.value, r.label) for r in services.assignable_roles(actor)]
        if instance is not None:
            self.fields["password"].required = False
            self.fields["password"].help_text = _("Leave empty to keep the current password.")
            if instance.pk == actor.pk:
                self.fields["role"].disabled = True  # cannot change your own role
                self.fields["role"].choices = [(instance.role, instance.get_role_display())]

    def clean_phone(self):
        return services.clean_staff_phone(self.cleaned_data["phone"],
                                          exclude_pk=getattr(self.instance, "pk", None))

    def clean_role(self):
        role = self.cleaned_data["role"]
        services.check_role_change(self.actor, self.instance, role)
        return role

    def clean_password(self):
        password = self.cleaned_data.get("password")
        if password:
            validate_password(password)
        return password

    def save(self):
        d = self.cleaned_data
        if self.instance is None:
            return User.objects.create_user(d["phone"], d["password"], name=d["name"], role=d["role"],
                                            tenant=self.actor.tenant)
        user = self.instance
        user.name, user.phone, user.role = d["name"], d["phone"], d["role"]
        if d.get("password"):
            user.set_password(d["password"])
        user.save()
        return user


class PrincipalForm(forms.Form):
    name = forms.CharField(label=_("Company name"), max_length=150,
                           widget=forms.TextInput(attrs={"autofocus": True}))

    def __init__(self, *args, instance=None, **kwargs):
        self.instance = instance
        if instance is not None:
            kwargs.setdefault("initial", {"name": instance.name})
        super().__init__(*args, **kwargs)

    def clean_name(self):
        return catalog_services.clean_principal_name(self.cleaned_data["name"],
                                                     exclude_pk=getattr(self.instance, "pk", None))

    def save(self):
        return catalog_services.save_principal(
            name=self.cleaned_data["name"],
            is_active=True if self.instance is None else self.instance.is_active,
            instance=self.instance,
        )
