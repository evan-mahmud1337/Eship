"""Bangladeshi mobile number normalisation. Canonical form: +8801XXXXXXXXX."""
import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_LOCAL = re.compile(r"^01[3-9]\d{8}$")


def normalize_bd_phone(raw: str) -> str:
    """Accepts 01XXXXXXXXX, 8801…, +8801…, with spaces/dashes and Bengali digits."""
    if raw is None:
        raise ValidationError(_("Enter a valid mobile number."))
    digits = re.sub(r"[\s\-()]", "", str(raw).translate(_BN_DIGITS))
    if digits.startswith("+"):
        digits = digits[1:]
    if digits.startswith("880"):
        digits = digits[2:]  # keep the leading 0 of the local number
    if not _LOCAL.match(digits):
        raise ValidationError(_("Enter a valid mobile number."))
    return "+88" + digits
