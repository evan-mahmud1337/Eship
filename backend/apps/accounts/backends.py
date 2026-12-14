from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import ValidationError

from .phone import normalize_bd_phone


class PhoneBackend(ModelBackend):
    """ModelBackend that accepts a mobile number in any common format (incl. the admin login form)."""

    def authenticate(self, request, username=None, password=None, phone=None, **kwargs):
        raw = phone if phone is not None else username
        try:
            phone = normalize_bd_phone(raw)
        except ValidationError:
            return None
        return super().authenticate(request, phone=phone, password=password, **kwargs)
