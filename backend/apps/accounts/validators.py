"""Password validators with our own (translated) messages. Django ships no Bengali for these."""
from django.contrib.auth import password_validation as pv
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class MinimumLengthValidator(pv.MinimumLengthValidator):
    def validate(self, password, user=None):
        if len(password) < self.min_length:
            raise ValidationError(_("Password must be at least %(min_length)d characters.")
                                  % {"min_length": self.min_length}, code="password_too_short")

    def get_help_text(self):
        return _("Password must be at least %(min_length)d characters.") % {"min_length": self.min_length}


class CommonPasswordValidator(pv.CommonPasswordValidator):
    def validate(self, password, user=None):
        try:
            super().validate(password, user)
        except ValidationError:
            raise ValidationError(_("This password is too easy to guess. Choose another."),
                                  code="password_too_common")

    def get_help_text(self):
        return _("Do not use a commonly used password.")
